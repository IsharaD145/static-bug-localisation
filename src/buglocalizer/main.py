from git_handler import clone_repo, get_git_diff,save_git_diff,get_source
from refactoring_handler import get_refactorings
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

    changes_grouped = {}
    for change in unidiff_parse_changes:
        #change - {'file': 'src/main/java/com/example/checkout/discount/MemberDiscountPolicy.java', 'type': 'added', 'line_number': 11, 'code': 'if (subtotalCents > THRESHOLD_CENTS) {'}
        if change["type"] == ChangeType.REMOVED:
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


    # changed files filteration
    source_code_files = []
    for group in changes_grouped.values():
    #     group - (
    #     'src/main/java/com/example/checkout/discount/MemberDiscountPolicy.java',
    #     <SourceVersion.PARENT: 'parent'>
    #      ): {
    #     'file': 'src/main/java/com/example/checkout/discount/MemberDiscountPolicy.java',
    #     'version': <SourceVersion.PARENT: 'parent'>,
    #     'lines': [3, 6, 11]
    # }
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
    print(result.stderr)
    mappings = json.loads(result.stdout)
    print(result.stdout)
    
    #Refactoringminer run
    usable_refactors = get_refactorings(java_path, repo_path, bic)
    print(usable_refactors)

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



#------------------------------------------------------------------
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