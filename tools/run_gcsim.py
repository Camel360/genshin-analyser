"""Run a user-installed local gcsim CLI. No download, update, server or browser flags."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent.parent

def run_local(executable,config,output):
    executable=Path(executable).resolve(); config=Path(config).resolve(); output=Path(output).resolve()
    private=(ROOT/'data/accounts/simulations').resolve()
    if not executable.is_file() or executable.name.lower() not in ('gcsim.exe','gcsim'):
        raise ValueError('Provide the path to your installed gcsim CLI.')
    if not config.is_file() or config.stat().st_size>1024*1024:
        raise ValueError('Provide a local config file under 1 MiB.')
    if not output.is_relative_to(private): raise ValueError('Results must stay in the ignored data/accounts/simulations directory.')
    if output.exists(): raise ValueError('Output already exists; choose a new filename to preserve the prior result.')
    output.parent.mkdir(parents=True,exist_ok=True)
    options=dict(timeout=60,capture_output=True,text=True,shell=False)
    if sys.platform=='win32': options['creationflags']=subprocess.CREATE_NO_WINDOW
    version=subprocess.run([str(executable),'-version'],**options)
    if version.returncode: raise ValueError('Installed CLI version check failed; no simulation executed.')
    result=subprocess.run([str(executable),'-c',str(config),'-out',str(output)],**options)
    if result.returncode or not output.is_file(): raise ValueError('gcsim did not produce a successful result. Review the draft with your installed version.')
    json.loads(output.read_text(encoding='utf-8'))  # Reject an invalid result, without inventing metrics.
    metadata=dict(engine='gcsim',version=version.stdout.strip()[:200],config=str(config),result=str(output),
        note='External local simulation result. Inspect assumptions; not merged into Team Lab heuristic ranking.')
    output.with_suffix(output.suffix+'.metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    return metadata

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',required=True); parser.add_argument('--config',required=True)
    parser.add_argument('--name',default='result.json')
    args=parser.parse_args()
    if Path(args.name).name!=args.name or not args.name.endswith('.json'): parser.error('Use a plain .json result filename.')
    try:
        print(json.dumps(run_local(args.exe,args.config,ROOT/'data/accounts/simulations'/args.name)))
    except (ValueError,OSError,subprocess.TimeoutExpired):
        parser.exit(1,'Local simulation failed or is unavailable. No Team Lab ranking was changed.\n')
