"""Tiny to-do list. Usage: todo.py add TEXT [-p N] | list | done ID | rm ID"""
import json
import os
import sys

PATH = os.environ.get("TODO_FILE", os.path.expanduser("~/.todo.json"))


def load():
    if not os.path.exists(PATH):
        return []
    with open(PATH) as f:
        return json.load(f)


def save(tasks):
    with open(PATH, "w") as f:
        json.dump(tasks, f)


def next_id(tasks):
    return len(tasks) + 1


def add(args):
    prio = 3
    if "-p" in args:
        i = args.index("-p")
        prio = int(args[i + 1])
        del args[i:i + 2]
    tasks = load()
    tasks.append({"id": next_id(tasks), "text": " ".join(args), "prio": prio, "done": False})
    save(tasks)


def show():
    for t in sorted(load(), key=lambda t: t["prio"]):
        if not t["done"]:
            print(f'{t["id"]:>3} [{t["prio"]}] {t["text"]}')


def done(task_id):
    tasks = load()
    for t in tasks:
        if t["id"] == task_id:
            t["done"] = True
    save(tasks)


def rm(task_id):
    save([t for t in load() if t["id"] != task_id])


def main(argv):
    if not argv:
        print(__doc__)
        return
    cmd, rest = argv[0], argv[1:]
    if cmd == "add":
        add(rest)
    elif cmd == "list":
        show()
    elif cmd == "done":
        done(int(rest[0]))
    elif cmd == "rm":
        rm(int(rest[0]))


if __name__ == "__main__":
    main(sys.argv[1:])
