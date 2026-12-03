"""Replay the transmitted ARM log lines through the actual C++ ESP receiver parser."""
import json
from pathlib import Path
import subprocess
import tempfile

here=Path(__file__).resolve().parent
arm=json.loads((here/'results.json').read_text())
lines=[line for run in arm for line in run['uart_lines']]
with tempfile.TemporaryDirectory() as folder:
    dest=Path(folder)/'parse'
    code=r'''
#include "protocol.h"
#include <stdio.h>
int main(){
    char line[64]; Sample result{};
    while(fgets(line,sizeof line,stdin)){
        line[strcspn(line,"\n")]=0;
        if(!telemetry(line,result))return 2;
        printf("%u %d %d\n",(unsigned)result.seq,result.run,result.rail);
    }
}
'''
    subprocess.run(['c++','-std=c++11','-Wall','-Werror','-x','c++','-', '-I',str(here.parent/'comms/src'),'-o',str(dest)],input=code,text=True,check=True)
    decoded=subprocess.run([str(dest)],input='\n'.join(lines)+'\n',capture_output=True,text=True,check=True).stdout.splitlines()
    assert decoded==[' '.join(token.split('=')[1] for token in line.split(',')[1:]) for line in lines]
print(f'ARM TX → host build of ESP parser: {len(decoded)} frames match.')
