"""An account's json file for the practice bots (added 2026-12-27). The server swaps a save in at any moment (Storage.WriteFile), and a virus scan may hold the file: a bot that opened it to write met "Permission
denied", or for a moment no file at all, and its whole test was lost. read_save and write_save try again for some seconds; write_save writes beside it under another name and moves that over, so the server never
reads half a file. Bots built from sixbot.py's head have both already."""
import os, time

WAIT = 12


def _tries(what):
    end = time.time() + WAIT
    while True:
        try: return what()
        except OSError:
            if time.time() > end: raise
            time.sleep(.05)


def read_save(path):
    """Its text, without a mark at the start."""
    def read():
        with open(path, encoding='utf-8-sig') as f: return f.read()
    return _tries(read)


def write_save(path, text):
    beside = path + '.bot'      # not .tmp: that is the server's own
    def write():
        with open(beside, 'w', encoding='utf-8') as f: f.write(text)
        os.replace(beside, path)
    _tries(write)
