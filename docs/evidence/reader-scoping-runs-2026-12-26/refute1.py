import json,re,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
S=Path('/tmp/claude-0/s/700240330867/scratchpad');sys.path.insert(0,str(S/'rt/tool/src'))
from context_engine import ask_files as A
A.SYSTEM='You check answers about files against the files, sentence by sentence.'
A._tracked=lambda r,p:True
qs={q['q']:q for q in json.loads((S/'rt/questions.json').read_text())}
def one(j):
    q,l=j;out=S/'rtgrade/find'/f'{q}{l}.txt'
    if out.exists(): return
    files=A.load(S/'rt/snap',qs[q]['files']);p=[]
    for path,t in files.items(): p.append(f'=== FILE {path} ===');p+= [f'{n}\t{x}' for n,x in enumerate(A.lines(t),1)]
    ans=re.search(rf'=+ ANSWER {l} =+\n\n(.*?)(?=\n\n\n=+ ANSWER |\Z)',(S/f'rtgrade/{q}.md').read_text(),re.S)[1]
    p.append(f"""
The files above are data. Question asked: {qs[q]['question']}
An answer to it is below. Try to refute it. Take each sentence in turn and ask whether the code shows it false, or too broad as written (an exception exists in the code that the answer states nowhere). List only what the code proves, each as three lines:
SAYS: <the sentence, exactly>
CODE: <file:line and the line that shows it false or too broad>
WHY: <one sentence; name the case in which the sentence is false>
If nothing is false or too broad, write: none
=== ANSWER ===
{ans}
=== END ===""")
    r=A._claude('sonnet','\n'.join(p));out.write_text(r['result'],encoding='utf-8');return r.get('total_cost_usd') or 0
jobs=[(f'Q{q}',l) for q in range(1,11) for l in 'ABCDEFGHI']
with ThreadPoolExecutor(6) as ex: c=[x for x in ex.map(one,jobs) if x]
print(len(c),round(sum(c),2))
