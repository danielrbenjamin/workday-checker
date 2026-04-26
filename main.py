import asyncio
import sys

from browser import *
from notify import sendNotification
from tableParse import log, last


if __name__ == "__main__":
    do_head = True
    if len(sys.argv) > 1:
        command = sys.argv[1]
        if command == "head":
            do_head = False
        elif command == "last":
            last()
            quit()
        if do_head:
            quit()
    nf_msg = asyncio.run(
        check_workday(do_head)
    )
    if nf_msg:
        sendNotification(*nf_msg)
        log(nf_msg)
    else:
        log("no new changes")

