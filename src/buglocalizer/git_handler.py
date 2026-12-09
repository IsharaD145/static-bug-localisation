import os #interact with the operating system
import subprocess #run external commands or programs.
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

#get the git diff
def get_git_diff(repo_path, bic):
    result = subprocess.run(["git", "diff", bic + "^", bic], #parent commit
                            cwd=repo_path,                   #working path      
                            capture_output=True,             #store 
                            text=True,                       #convert the output into string
                            check=True)                      #raise error if command fails
    logging.info("Git diff retrieved successfully")
    return result.stdout

#saving the diff extracted on file
def save_git_diff(diff, bic):
    folder = "outputs"

    if not os.path.exists(folder):
        os.mkdir(folder)

    commit_folder = os.path.join(folder,bic)

    if not os.path.exists(commit_folder):
        os.mkdir(commit_folder)

    file_path = os.path.join(commit_folder,"changes.diff")

    with open(file_path, "w") as file:
        file.write(diff)

    logging.info("Git diff saved successfully")

#Get the source version at the BIC
def get_bic_source(repo_path, bic):
    subprocess.run(
        ["git","switch","--detach",bic],
        cwd=repo_path,
        check=True
        )
    logging.info("source code recieved at BIC: %s",bic)
    return  repo_path

#Get parent version of the source
def get_parent_source(repo_path, bic, file_path):
    result = subprocess.run(
        ["git", "show", bic + "^:"+ file_path],
        cwd=repo_path,
        capture_output=True,
        text=True,
        check=True
    )

    logging.info("Parent source retrieved : %s", file_path)
    return result.stdout