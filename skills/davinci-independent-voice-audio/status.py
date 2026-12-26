# Prepend expected_project, job, name, src, props, start, frames from submission.
s=project.GetRenderJobStatus(job)
result=dict(status=s,verified=False)
if s and s.get('JobStatus')=='Complete' and s.get('CompletionPercentage')==100:
    a=project.GetCurrentTimeline()
    if project.GetName()==expected_project and a and a.GetName()==name and a.GetTrackCount('audio')==1:
        items=a.GetItemListInTrack('audio',1)
        if len(items)==1:
            c=items[0]
            result['verified']=(c.GetMediaPoolItem().GetClipProperty('File Path')==src and c.GetSourceStartFrame()==0 and c.GetStart(True)==start and c.GetDuration(True)==frames and c.GetProperty()==props)
