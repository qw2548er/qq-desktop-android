import gzip, re, subprocess, sys
def parse(paths):
    pkgs={}
    for p in paths:
        data=gzip.open(p,'rt',errors='ignore').read()
        for st in data.split('\n\n'):
            d={}
            for line in st.split('\n'):
                if ': ' in line:
                    k,v=line.split(': ',1); d[k]=v
            if 'Package' in d: pkgs.setdefault(d['Package'], d)
    return pkgs
def installed(n):
    r=subprocess.run(['dpkg-query','-W','-f=${Status}',n],capture_output=True,text=True)
    return r.returncode==0 and 'install ok installed' in r.stdout
def norm(s): return re.sub(r'\s*\(.*?\)|\s*\[.*?\]|\s*<.*?>','',s).strip().split(':')[0]
def resolve(roots, pkgs):
    sel=set()
    def add(n):
        if n in sel or (n not in roots and installed(n)): return
        if n not in pkgs: print('!! unknown', n, file=sys.stderr); return
        sel.add(n)
        d=pkgs[n]
        for grp in (d.get('Pre-Depends','')+', '+d.get('Depends','')).split(','):
            grp=grp.strip()
            if not grp: continue
            alts=[norm(a) for a in grp.split('|')]
            if any(installed(a) for a in alts): continue
            pick=next((a for a in alts if a in pkgs), None)
            if pick: add(pick)
            else: print('!! unsat', n, alts, file=sys.stderr)
    for r in roots: add(r)
    return sel
if __name__=='__main__':
    pkgs=parse(['/sdcard/Download/QQ/apt/main.gz','/sdcard/Download/QQ/apt/universe.gz'])
    roots=sys.argv[1:]
    print(' '.join(sorted(resolve(roots,pkgs))), file=sys.stderr)
    for n in sorted(resolve(roots,pkgs)):
        d=pkgs[n]; print(f"{n}\t{d.get('Version')}\t{d.get('Size')}\t{d.get('Filename')}")
