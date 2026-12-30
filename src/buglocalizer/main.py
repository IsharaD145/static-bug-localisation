from git_handler import clone_repo, get_git_diff, save_git_diff,get_source
from diff_parser import parse_diff
from pprint import pformat
from datetime import datetime
from constants import ChangeType,SourceVersion,FileStatus
from refactoring_handler import get_refactorings
import json 
import logging
import os
import subprocess
import difflib

#create logs folder
if not os.path.exists("logs"):
    os.mkdir("logs")

time_format = str(datetime.now())
log_file = "logs/" + time_format + ".log"

logging.basicConfig(
    filename=log_file,
    filemode="w",
    level=logging.INFO, 
    format="%(asctime)s - %(levelname)s: %(message)s"
)

def log_levels(title, data):
    if isinstance(data,str):
        content = data
    else:
        content = pformat(data, sort_dicts=False)
    logging.info("\n%s\n%s\n%s",
                 "="*60,
                 title,
                 content)
#------------------------------------------------------------------------------------------
#reading the input file which has the repo link, BIC and BFC
input_file = open("input.json", "r")
data = json.load(input_file)
input_file.close()

url = data["repo_url"]
bic = data["bic"]
logging.info("Input data loaded successfully")

#cloning the repo
repo_path = clone_repo(url) #repo/java-testing-project

#getting the diff (PR diff)
diff = get_git_diff(repo_path,bic)
logging.info("extracted git diff")
log_levels("01 - ORIGINAL EXTRACTED GIT DIFF", diff) #logging

#Structuring the diff using unidiff
unidiff_parse_changes = parse_diff(diff)
log_levels("02 - UNIDIFF PARSED CHANGES", unidiff_parse_changes)   #logging

#adding the version to check and the line numbers per each file
changes_grouped = {}
for change in unidiff_parse_changes:
    if change["type"] == ChangeType.REMOVED:
        version = SourceVersion.PARENT
    else:
        version = SourceVersion.BIC

    key = (change["file"], version)

    if key not in changes_grouped:
        changes_grouped[key] = {
            "file": change["file"],
            "file_status": change["file_status"],
            "version": version,
            "lines":[]
        }
    changes_grouped[key]["lines"].append(change["line_number"])
log_levels("03 - GROUPED CHANGES", changes_grouped) #logging

# changed files filteration
source_code_files = []
for group_file in changes_grouped.values():
    if group_file["version"] == SourceVersion.PARENT:
        commit = bic + "^"
        opposite_version = SourceVersion.BIC
        opposite_commit = bic
    else:
        commit = bic
        opposite_version = SourceVersion.PARENT
        opposite_commit = bic + "^"

    group_file["source"] = get_source(repo_path, commit, group_file["file"])
    source_code_files.append(group_file)

    opposite_key = (group_file["file"],opposite_version)

    if opposite_key not in changes_grouped:
        if group_file["file_status"] in (FileStatus.ADDED, FileStatus.DELETED):
            opposite_source = ""
        else:
            opposite_source = get_source(repo_path, opposite_commit, group_file["file"])

        source_code_files.append({
            "file": group_file["file"],
            "file_status": group_file["file_status"],
            "version": opposite_version,
            "lines":[],
            "source": opposite_source
        })
log_levels("04 - RETRIEVED ORIGINAL SOURCE FILES", source_code_files) #logging

# calling java parser to identify the methods
java_path = os.pathsep.join(["java-analyzer/target/classes","java-analyzer/target/dependency/*"])
result = subprocess.run(["java", "-cp", java_path, "org.buglocalizer.Main"],
                        input = json.dumps({"files":source_code_files}),
                        capture_output=True,
                        text=True,
                        check=True
                        )
java_results = json.loads(result.stdout) 
mappings = java_results["mappings"]
cleaned_files = java_results["cleaned_files"] #cleaned files without comments as an array
all_declarations = java_results["all_declarations"]

log_levels("05 - JAVAPARSER METHOD MAPPINGS", mappings) #logging
log_levels("5.1 - ALL METHOD AND CONSTRUCTOR DECLARATIONS", all_declarations)
log_levels("06 - COMMENT-MASKED SOURCE FILES", cleaned_files)  #logging

# Grouping the parent and bic versions of each file under a same record
file_versions = {}
for item in cleaned_files:
    file_path = item["file"]
    version = item["version"]

    if file_path not in file_versions:
        file_versions[file_path] = {}

    file_versions[file_path][version] = item["source"]
log_levels("07 - GROUPED PARENT AND BIC SOURCES", file_versions) #logging

# Identifying the meaningful changes diff
clean_diff = ""
for file_path, versions in file_versions.items():
    diff_lines = difflib.unified_diff(
        versions["parent"].splitlines(keepends=True),
        versions["bic"].splitlines(keepends=True),
        fromfile="a/" + file_path,
        tofile="b/" + file_path
    )
    file_diff = "".join(diff_lines)
    clean_diff += file_diff

    log_levels("08 - GENERATED DIFF: " + file_path, file_diff) #logging

# meaningful changed lines
meaningful_changes = []
meaningful_locations = set()
for record in parse_diff(clean_diff):
    if record["code"]:
        if record["type"] == ChangeType.REMOVED:
            version = SourceVersion.PARENT
        else:
            version = SourceVersion.BIC

        record["version"] = version
        meaningful_changes.append(record)

        meaningful_locations.add(
            (record["file"], version, record["line_number"])
        )
log_levels("09 - MEANINGFUL CODE CHANGES", meaningful_changes)
log_levels("09.1 - FILTERED DATA : MEANINGFUL CODE LOCATIONS", meaningful_locations)

# finding the methods related to the meaningful mappings identified by the java parser before
meaningful_mappings = []
for mapping in mappings:
    location = (mapping["file"], mapping["version"], mapping["line"])
    if location in meaningful_locations:
        meaningful_mappings.append(mapping)
log_levels("10 - MEANINGFUL JAVAPARSER MAPPINGS", meaningful_mappings)


# grouping the changes identified to the file level
meaningful_mappings_grouped = {}
for mapping in meaningful_mappings:
    key = (mapping["file"],
           mapping["version"],
           mapping.get("class"),
           mapping.get("method"),
           mapping.get("constructor"))

    if key not in meaningful_mappings_grouped:
        meaningful_mappings_grouped[key] = []

    meaningful_mappings_grouped[key].append(mapping["line"])
log_levels("11 - GROUPED MEANINGFUL CHANGES", meaningful_mappings_grouped)

# classifying declarations independently on parent and bic version
parent_declarations = set()
bic_declarations = set()
for declaration in all_declarations:
    key = (declaration["file"],
           declaration["class"],
           declaration.get("method"),
           declaration.get("constructor"))

    if declaration["version"] == SourceVersion.PARENT:
        parent_declarations.add(key)

    elif declaration["version"] == SourceVersion.BIC:
        bic_declarations.add(key)

log_levels("12 - PARENT DECLARATIONS", parent_declarations)
log_levels("13 - BIC DECLARATIONS", bic_declarations)

# compare parent and bic declarations
matched_declarations = parent_declarations.intersection(bic_declarations)
parent_only = parent_declarations - bic_declarations
bic_only = bic_declarations - parent_declarations

log_levels("14 - MATCHED DECLARATIONS", matched_declarations)
log_levels("15 - PARENT ONLY DECLARATIONS", parent_only)
log_levels("16 - BIC ONLY DECLARATIONS", bic_only)

#Detect Refactorings
refactorings = get_refactorings(java_path, repo_path, bic)
log_levels("17 - DETECTED REFACTORINGS", refactorings)

# Identify method rename and move refactorings
method_capture_refactorings = []
for refactoring in refactorings:
    if refactoring["type"] in (
        "RENAME_METHOD",
        "MOVE_OPERATION",
        "MOVE_AND_RENAME_OPERATION"
    ):
        method_capture_refactorings.append(refactoring)
log_levels("18 - METHOD RENAME AND MOVE REFACTORINGS", method_capture_refactorings)
