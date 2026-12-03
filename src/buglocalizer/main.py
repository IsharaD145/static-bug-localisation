from git_handler import clone_repo, get_git_diff,save_git_diff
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

    unidiff_parse_changes = parse_diff(diff)

    for change in unidiff_parse_changes:
        print(change)
  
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