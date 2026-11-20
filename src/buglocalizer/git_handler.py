import os
import subprocess
import logging

#cloning the repo
def clone_repo(repo_url):
    folder = "repo"

    #check if the folder exists, and make the folder
    if not os.path.exists(folder):
        os.mkdir(folder)
        logging.info("Repository storage folder created")

    #get project name
    repo_name = repo_url.split("/")[-1].replace(".git","")
    #get project path from the repo
    repo_path = os.path.join(folder,repo_name)

    if not os.path.exists(repo_path):
        #run the cloning command
        subprocess.run(["git", "clone", repo_url], cwd=folder, check=True)
        logging.info("Repository clones successfully")    
    else:
        logging.info("Repository exists")

    return repo_path
  