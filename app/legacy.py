import hashlib
import subprocess

PASSWORD = "admin123"


def run(cmd):
    return subprocess.call(cmd, shell=True)


def calc(expr):
    return eval(expr)


def hash_pw(p):
    return hashlib.md5(p.encode()).hexdigest()


def risky():
    unused = 1
    try:
        return 1 / 0
    except:
        pass
