from git_handler import clone_repo, get_git_diff, save_git_diff,get_source
from diff_parser import parse_diff
from pprint import pformat
from datetime import datetime
from constants import ChangeType,SourceVersion,FileStatus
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
bfc = data["bfc"]
logging.info("Input data loaded successfully")

#cloning the repo
repo_path = clone_repo(url) #repo/java-testing-project

#getting the diff (PR diff)
diff = get_git_diff(repo_path,bic)
logging.info("extracted git diff")
log_levels("01 - ORIGINAL EXTRACTED GIT DIFF", diff) #logging

#save the diff
save_git_diff(diff,bic)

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
    #     group - (
    #     'src/main/java/com/example/checkout/discount/MemberDiscountPolicy.java',
    #     <SourceVersion.PARENT: 'parent'>
    #      ): {
    #     'file': 'src/main/java/com/example/checkout/discount/MemberDiscountPolicy.java',
    #     'version': <SourceVersion.PARENT: 'parent'>,
    #     'lines': [3, 6, 11]
    # }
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
log_levels("05 - JAVAPARSER METHOD MAPPINGS", mappings) #logging
log_levels("06 - COMMENT-MASKED SOURCE FILES", cleaned_files)  #logging

# Getting the parent and bic versions of each file 
file_versions = {}
for item in cleaned_files:
    file_path = item["file"]
    version = item["version"]

    if file_path not in file_versions:
        file_versions[file_path] = {}

    file_versions[file_path][version] = item["source"]
#         {
#     "MemberDiscountPolicy.java": {
#         "parent": "Original source without comments",
#         "bic": "Updated source without comments"
#     }
# }
log_levels("07 - GROUPED PARENT AND BIC SOURCES", file_versions) #logging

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

meaningful_changes = parse_diff(clean_diff)
log_levels("09 - MEANINGFUL CODE CHANGES", meaningful_changes)


#----------------------------------------------------------------------------------------
parent_methods = set()
bic_methods = set()
for mapping in mappings:
    #     mapping - {
    #     "file": "src/main/java/com/example/checkout/discount/MemberDiscountPolicy.java",
    #     "version": "parent",
    #     "line": 11,
    #     "method": "calculateDiscount(int)"
    # }
    method = (mapping["file"],mapping["method"])
    if mapping["version"] == SourceVersion.PARENT:
        parent_methods.add(method)

    elif mapping["version"] == SourceVersion.BIC:
        bic_methods.add(method)

match_methods = parent_methods.intersection(bic_methods)
parent_only_methods = parent_methods - bic_methods
bic_only_methods = bic_methods - parent_methods

print("Matched methods: ",match_methods)
print("Parent only: ", parent_only_methods)
print("BIC only: ", bic_only_methods)