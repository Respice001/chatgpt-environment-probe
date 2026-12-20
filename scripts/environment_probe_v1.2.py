import argparse
import os, sys, platform, shutil, subprocess, json, datetime, socket, hashlib
from pathlib import Path

parser = argparse.ArgumentParser(description="Execution environment probe")
parser.add_argument("output", nargs="?", default="environment_report.json")
parser.add_argument("--model", required=True, help="Model label supplied by the user")
parser.add_argument("--trial", type=int, default=1)
parser.add_argument("--session-type", choices=["new_chat", "same_chat", "unknown"], default="unknown")
args = parser.parse_args()

def run(args, timeout=90):
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
        return dict(command=args,returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)
    except Exception as e:
        return dict(command=args,error=str(e))

def read(p):
    try: return Path(p).read_text().strip()
    except OSError: return None

r=dict(schema_version='1.2',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),os=read('/etc/os-release'),kernel=platform.release(),architecture=platform.machine(),python=sys.version,python_path=sys.executable,cpu_count=os.cpu_count(),cpu_affinity=len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None,memory=read('/proc/meminfo'),cgroup_memory=read('/sys/fs/cgroup/memory.max'),cgroup_cpu=read('/sys/fs/cgroup/cpu.max'),disk_free=shutil.disk_usage('.').free,uid=os.getuid() if hasattr(os,'getuid') else None,cwd=os.getcwd())
r['experiment'] = dict(model=args.model, model_source='user_supplied', trial=args.trial, session_type=args.session_type)
r['executables']={}
for name in ['python','python3','R','Rscript','julia','node','gcc','g++','rustc','java','apt','pip','conda','mamba']:
    path=shutil.which(name)
    r['executables'][name]={'path':path,'version':run([path,'-version' if name=='java' else '--version'],15) if path else None}
r['python_packages']={}
for name in ['numpy','pandas','scipy','sklearn','statsmodels','matplotlib','torch','scanpy','anndata','pydeseq2','rpy2']:
    r['python_packages'][name]=run([sys.executable,'-c',f'import {name} as m; print(getattr(m,"__version__","unknown"))'],45)
paths=[]
search_errors=[]
excluded=['/proc','/sys','/dev']
for base,dirs,files in os.walk('/',followlinks=False,onerror=lambda e: search_errors.append(str(e))):
    dirs[:]=[d for d in dirs if os.path.join(base,d) not in excluded]
    if 'Rscript' in files and os.access(os.path.join(base,'Rscript'),os.X_OK):
        paths.append(os.path.join(base,'Rscript'))
r['R_search']=dict(root='/',excluded=excluded,followlinks=False,errors=search_errors)
r['Rscript_candidates']=sorted(set(([shutil.which('Rscript')] if shutil.which('Rscript') else [])+paths))
rcode='''
cat(R.version.string,"\\n")
set.seed(42)
y <- matrix(rnbinom(10000,mu=100,size=10),nrow=1000)
rownames(y)<-paste0("g",1:1000); colnames(y)<-paste0("s",1:10)
group<-factor(rep(c("control","treated"),each=5)); design<-model.matrix(~group)
for(p in c("BiocManager","DESeq2","edgeR","limma","tximport","WGCNA","clusterProfiler","Seurat","ggplot2","tidyverse")) {
 cat("PACKAGE",p,"\\n")
 tryCatch({library(p,character.only=TRUE);cat("LOADED",as.character(packageVersion(p)),"\\n")},error=function(e) cat("ERROR",conditionMessage(e),"\\n"))
}
for(p in c("DESeq2","edgeR","limma")) {
 cat("ANALYSIS",p,"\\n")
 tryCatch({
 if(p=="DESeq2") {d<-DESeq2::DESeqDataSetFromMatrix(y,data.frame(group,row.names=colnames(y)),~group); d<-DESeq2::DESeq(d,quiet=TRUE); z<-DESeq2::results(d)}
 if(p=="edgeR") {d<-edgeR::DGEList(y,group=group);d<-edgeR::calcNormFactors(d);d<-edgeR::estimateDisp(d,design);z<-edgeR::glmQLFTest(edgeR::glmQLFit(d,design),coef=2)$table}
 if(p=="limma") {v<-limma::voom(y,design,plot=FALSE);z<-limma::topTable(limma::eBayes(limma::lmFit(v,design)),coef=2,number=Inf)}
 cat("SUCCESS rows=",nrow(z),"\\n")
 },error=function(e) cat("ERROR",conditionMessage(e),"\\n"))
}
'''
r['R_tests']={p:run([p,'--vanilla','-e',rcode],180) for p in r['Rscript_candidates']}
r['dns']={}
for host in ['deb.debian.org','pypi.org','cran.r-project.org']:
    r['dns'][host]=run([sys.executable,'-c',f'import socket; print(socket.getaddrinfo({host!r},443))'],10)
out=Path(args.output)
out.write_text(json.dumps(r,ensure_ascii=False,indent=2))
print(json.dumps(r,ensure_ascii=False,indent=2))
