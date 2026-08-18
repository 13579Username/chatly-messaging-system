$ nano .gitignore

acer@Group8-PC4 MINGW64 /c/python-practice/chat_system (main)
$ git status
On branch main

No commits yet

Untracked files:
  (use "git add <file>..." to include in what will be committed)
        .gitignore
        form_chats.py
        main.py
        templates/

nothing added to commit but untracked files present (use "git add" to track)

acer@Group8-PC4 MINGW64 /c/python-practice/chat_system (main)
$ git add .

acer@Group8-PC4 MINGW64 /c/python-practice/chat_system (main)
$ git status
On branch main

No commits yet

Changes to be committed:
  (use "git rm --cached <file>..." to unstage)
        new file:   .gitignore
        new file:   form_chats.py
        new file:   main.py
        new file:   templates/base.html
        new file:   templates/chat.html
        new file:   templates/dashboard.html
        new file:   templates/login.html
        new file:   templates/register.html
        new file:   templates/users.html


acer@Group8-PC4 MINGW64 /c/python-practice/chat_system (main)
$ git commit -m "Initial commit -Chatly messaging system"
[main (root-commit) 6ecbf77] Initial commit -Chatly messaging system
 9 files changed, 4662 insertions(+)
 create mode 100644 .gitignore
 create mode 100644 form_chats.py
 create mode 100644 main.py
 create mode 100644 templates/base.html
 create mode 100644 templates/chat.html
 create mode 100644 templates/dashboard.html
 create mode 100644 templates/login.html
 create mode 100644 templates/register.html
 create mode 100644 templates/users.html

acer@Group8-PC4 MINGW64 /c/python-practice/chat_system (main)
$ git remote add origin https://github.com/13579Username/chatly-messaging-system.git

acer@Group8-PC4 MINGW64 /c/python-practice/chat_system (main)
$ git remove -v
git: 'remove' is not a git command. See 'git --help'.

The most similar command is
        remote

acer@Group8-PC4 MINGW64 /c/python-practice/chat_system (main)
$ git remote -v
origin  https://github.com/13579Username/chatly-messaging-system.git (fetch)
origin  https://github.com/13579Username/chatly-messaging-system.git (push)

acer@Group8-PC4 MINGW64 /c/python-practice/chat_system (main)
$ git push -u origin main
Enumerating objects: 12, done.
Counting objects: 100% (12/12), done.
Delta compression using up to 4 threads
Compressing objects: 100% (12/12), done.
Writing objects: 100% (12/12), 17.93 KiB | 524.00 KiB/s, done.
Total 12 (delta 2), reused 0 (delta 0), pack-reused 0 (from 0)
remote: Resolving deltas: 100% (2/2), done.
To https://github.com/13579Username/chatly-messaging-system.git
 * [new branch]      main -> main
branch 'main' set up to track 'origin/main'.
