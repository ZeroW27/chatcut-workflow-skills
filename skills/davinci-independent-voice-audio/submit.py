# Resolve MCP run_script only. Prepend expected_project, src, samples, rate, folder, name.
# Caller checks original identity and output absence before invocation.
def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def frame_count(samples, rate, fps):
    num, den = {23.976:(24000,1001),29.97:(30000,1001),59.94:(60000,1001)}.get(fps,(fps,1))
    require(num == int(num) and 0 < num <= 120*den and samples > 0 and rate > 0, 'unsupported timing')
    return (samples*int(num)+rate*den-1)//(rate*den)

def submit():
    require(project and project.GetName()==expected_project and not project.IsRenderingInProgress(), 'check project or queue')
    require(src.startswith('/') and src.lower().endswith('.wav') and '_达芬奇处理' not in src and '/达芬奇处理音频/' not in src, 'original WAV only')
    require(name==src.split('/')[-1][:-4]+'_达芬奇处理' and folder==src.rsplit('/',1)[0]+'/达芬奇处理音频','use standard workflow for custom paths')
    mp=project.GetMediaPool()
    root=mp.GetRootFolder()
    require(mp.GetCurrentFolder().GetUniqueId()==root.GetUniqueId(),'check media bin')
    tls=[project.GetTimelineByIndex(i+1) for i in range(project.GetTimelineCount())]
    names=[x.GetName() for x in tls]
    require(names.count('低音量A')==1 and name not in names,'template or timeline collision')
    t=tls[names.index('低音量A')]
    preset='音频wav_32bit'
    require(preset in project.GetRenderPresetList(),'missing WAV preset')
    fair=resolve.GetFairlightPresets()
    jobs=project.GetRenderJobList() or []
    require(not any(x.get('TargetDir')==folder and x.get('OutputFilename')==name+'.wav' for x in jobs),'existing job')
    require(t.GetTrackCount('audio')==1 and t.GetTrackSubType('audio',1)=='stereo','check template')
    require(not any(t.GetItemListInTrack('video',i+1) for i in range(t.GetTrackCount('video'))),'check video')
    start=t.GetStartFrame()
    fps=float(t.GetSetting('timelineFrameRate'))
    frames=frame_count(samples,rate,fps)
    project.SetCurrentTimeline(t)
    require(project.GetCurrentTimeline().GetName()==t.GetName(),'template inactive')
    clips=t.GetItemListInTrack('audio',1)
    require(len(clips)==1,'template clip')
    props=clips[0].GetProperty()
    require(props.get('AudioVoiceIsolationEnabled') and props.get('AudioDialogueLevelerEnabled'),'check template effects')
    matches=[x for x in root.GetClipList() if x.GetClipProperty('File Path')==src]
    if not matches:
        matches=resolve.GetMediaStorage().AddItemListToMediaPool([src])
    require(matches and len(matches)==1 and matches[0].GetClipProperty('File Path')==src,'check import')
    m=matches[0]
    require(float(m.GetClipProperty('FPS'))==fps,'check timebase')
    a=t.DuplicateTimeline(name)
    require(a and a.GetName()==name,'duplicate failed')
    project.SetCurrentTimeline(a)
    require(project.GetCurrentTimeline().GetName()==name and a.GetStartFrame()==start and a.GetTrackSubType('audio',1)=='stereo','check duplicate')
    require(a.DeleteClips(a.GetItemListInTrack('audio',1),False),'placeholder')
    c=mp.AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=frames,recordFrame=start,trackIndex=1,mediaType=2)])[0]
    current=c.GetProperty()
    for k,v in props.items():
        if k.startswith(('AudioVoice','AudioDialogue')) or current.get(k)!=v:
            c.SetProperty(k,v)
    require(project.SetCurrentTimeline(t) and project.SetCurrentTimeline(a),'timeline switch')
    items=a.GetItemListInTrack('audio',1)
    require(len(items)==1 and a.GetTrackCount('audio')==1,'check clip count')
    c=items[0]
    require(c.GetProperty()==props and c.GetMediaPoolItem().GetClipProperty('File Path')==src,'effects or source mismatch')
    require(c.GetSourceStartFrame()==0 and c.GetStart(True)==start and c.GetDuration(True)==frames and a.GetEndFrame()==start+frames,'check head or coverage')
    require(project.LoadRenderPreset(preset),'preset load')
    require(project.SetRenderSettings(dict(ExportVideo=False,ExportAudio=True,TargetDir=folder,CustomName=name,SelectAllFrames=False,MarkIn=start,MarkOut=start+frames-1)),'render settings')
    j=project.AddRenderJob()
    print('job',j)
    require(j and all(x['JobId']!=j for x in jobs),'job id')
    job=next(x for x in project.GetRenderJobList() if x['JobId']==j)
    expected=dict(TargetDir=folder,OutputFilename=name+'.wav',TimelineName=name,IsExportVideo=False,IsExportAudio=True,MarkIn=start,MarkOut=start+frames-1,AudioBitDepth=32,AudioSampleRate=48000,AudioCodec='ieeefloat',VideoFormat='Wave',RenderMode='Single clip')
    require(all(job.get(k)==v for k,v in expected.items()) and float(job['FrameRate'])==fps,'job mismatch')
    require(not project.IsRenderingInProgress() and project.StartRendering([j],False),'check job status')
    return dict(job=j,props=props,start=start,frames=frames,fps=fps,fair=fair,path=folder+'/'+name+'.wav')

result=submit()
