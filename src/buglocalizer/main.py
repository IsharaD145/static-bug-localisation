from git_handler import clone_repo, get_git_diff,save_git_diff,get_source
from diff_parser import parse_diff
from constants import ChangeType,SourceVersion
import json 
import logging
from datetime import datetime
import os
import subprocess


def main():
    #reading the input file which has the repo link, BIC and BFC
    input_file = open("input.json", "r")
    data = json.load(input_file)
    input_file.close()

    url = data["repo_url"]
    bic = data["bic"]
    bfc = data["bfc"]
    logging.info("Input data loaded successfully")
    repo_path = clone_repo(url)

    diff = get_git_diff(repo_path,bic)
    logging.info("extracted git diff")

    save_git_diff(diff,bic)

    unidiff_parse_changes = parse_diff(diff) # holds the changed lines here extracted by unidiff
    # for change in unidiff_parse_changes:
    #     print(change)

    changes_grouped = {}
    for change in unidiff_parse_changes:
        #change - {'file': 'src/main/java/com/example/checkout/discount/MemberDiscountPolicy.java', 'type': 'added', 'line_number': 11, 'code': 'if (subtotalCents > THRESHOLD_CENTS) {'}
        if change["type"] == "removed":
            version = SourceVersion.PARENT
        else:
            version = SourceVersion.BIC

        key = (change["file"], version)

        if key not in changes_grouped:
            changes_grouped[key] = {
                "file": change["file"],
                "version": version,
                "lines":[]
            }

        changes_grouped[key]["lines"].append(change["line_number"])
    print("-------------changes grouped-------------------------")
    print(changes_grouped)

    # changed files filteration
    source_code_files = []
    for group in changes_grouped.values():

        if group["version"] == SourceVersion.PARENT:
            commit = bic + "^"
        else:
            commit = bic

        group["source"] = get_source(repo_path, commit, group["file"])

        source_code_files.append(group)

    java_path = os.pathsep.join(["java-analyzer/target/classes","java-analyzer/target/dependency/*"])
    # calling java parser to identify the methods
    result = subprocess.run(["java", "-cp", java_path, "org.buglocalizer.Main"],
                            input = json.dumps({"files":source_code_files}),
                            capture_output=True,
                            text=True,
                            check=True
                            )

    print("----------***********-----------------")
    print()
    mappings = json.loads(result.stdout)
    for mapping in mappings:
        print(mapping)

    #Refactoringminer run
    refactoring_data = subprocess.run(
        ["java","-cp", java_path, "org.buglocalizer.RefactoringAnalyzer", repo_path, bic],
        capture_output=True,
        text=True,
        check=True
    )

    # extracting the refactorings added by java
    refactors = []
    for line in refactoring_data.stdout.splitlines():
        if line.startswith("REFACTORING_JSON"):
            json_text = line.removeprefix("REFACTORING_JSON:")
            refactors = json.loads(json_text)
            break

    # extracting only usable once 
    usable_refactors = []
    for refactor in refactors:
        is_test = False

        for path in refactor["files"]:
            folder = path.lower().split("/")

            if "test" is folder or "tests" in folder:
                is_test = True
                break

        if not is_test:
            usable_refactors.append(refactors)

    print("refactoring output:", usable_refactors)
    print()

    parent_methods = set()
    bic_methods = set()

    for mapping in mappings:
        method = (mapping["file"],mapping["method"])
        if mapping["version"] == SourceVersion.PARENT:
            parent_methods.add(method)

        elif mapping["version"] == SourceVersion.BIC:
            bic_methods.add(method)

    match_methods = parent_methods.intersection(bic_methods)
    print("Matched methods:",match_methods)



  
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

main()