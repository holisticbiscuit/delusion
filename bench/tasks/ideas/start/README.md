# todo

A tiny to-do list for the terminal. Tasks live in one JSON file (`~/.todo.json`, or the path in `TODO_FILE`).

    python todo.py add "buy milk" -p 2     add a task, priority 1 (high) to 3 (low), default 3
    python todo.py list                    show open tasks, highest priority first
    python todo.py done 4                  mark task 4 done
    python todo.py rm 4                    delete task 4
