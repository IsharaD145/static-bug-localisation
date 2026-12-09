from git_handler import clone_repo, get_git_diff,save_git_diff,get_bic_source, get_parent_source
from diff_parser import parse_diff
import json 
import logging
from datetime import datetime
import os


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
    for change in unidiff_parse_changes:
        print(change)

    source_version_after_bic = get_bic_source(repo_path,bic)
    file_path = unidiff_parse_changes[0]["file"]
    parent_source = get_parent_source(repo_path,bic, file_path)
    print("====================================")
    print(parent_source)
  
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