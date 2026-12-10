"""Save a reader batch as gzip without first allocating an uncompressed file."""

import gzip
import shutil
import subprocess
import sys


if __name__ == "__main__":
    output, *command = sys.argv[1:]
    with gzip.open(output, "xb", compresslevel=1) as archive:
        with subprocess.Popen(command, stdout=subprocess.PIPE) as reader:
            shutil.copyfileobj(reader.stdout, archive)
    raise SystemExit(reader.returncode)
