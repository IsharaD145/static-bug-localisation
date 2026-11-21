from git_handler import clone_repo, get_git_diff,save_git_diff
from diff_parser import parse_diff
import json 
import logging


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
  

logging.basicConfig(
    level=logging.INFO, 
    format="%(levelname)s: %(message)s"
)

main()