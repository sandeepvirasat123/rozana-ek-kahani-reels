"""Join the 4 part reels into one full story video (removes the 'next part' cards of parts 1-3).
python3 tools/combine.py OUTDIR  ->  OUTDIR/<file> Full Story.mp4"""
import sys,os,glob,json,subprocess
d=sys.argv[1]; parts=sorted(glob.glob(f'{d}/* Part [1-4].mp4'))
assert len(parts)==4, f'need 4 parts, found {parts}'
ins=[]; fl=[]
for i,p in enumerate(parts):
    meta=json.load(open(p+'.json')) if os.path.exists(p+'.json') else {}
    end=meta.get('end_card_start') if i<3 else None
    ins+=['-i',p]
    fl.append(f'[{i}:v]{"trim=0:"+str(end)+"," if end else ""}setpts=PTS-STARTPTS[v{i}];[{i}:a]{"atrim=0:"+str(end)+"," if end else ""}asetpts=PTS-STARTPTS[a{i}]')
base=os.path.basename(parts[0]).rsplit(' Part ',1)[0]; out=f'{d}/{base} Full Story.mp4'
fc=';'.join(fl)+';'+''.join(f'[v{i}][a{i}]' for i in range(4))+'concat=n=4:v=1:a=1[v][a]'
subprocess.run(['ffmpeg','-y','-loglevel','error',*ins,'-filter_complex',fc,'-map','[v]','-map','[a]','-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',out],check=True)
print(out)
