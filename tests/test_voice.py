"""Exercise MCP scripts without media, a running editor or a real home directory."""
from fractions import Fraction
from math import ceil
from pathlib import Path
import runpy
import sys
import tempfile
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
NAME = 'davinci-independent-voice-audio'
PACKAGE = ROOT/'skills'/NAME


def check_render(mismatch=False):
    project, resolve, template, timeline, clip, media = [MagicMock() for _ in range(6)]
    src = '/synthetic/test.wav'
    name = 'test_达芬奇处理'
    folder = '/synthetic/达芬奇处理音频'
    props = dict(AudioVoiceIsolationEnabled=True, AudioDialogueLevelerEnabled=True)
    env = dict(project=project, resolve=resolve, expected_project='Synthetic',
               src=src, name=name, folder=folder, samples=48001, rate=48000)
    project.GetName.return_value = 'Synthetic'
    project.IsRenderingInProgress.return_value = False
    project.GetTimelineCount.return_value = 1
    project.GetTimelineByIndex.return_value = template
    project.GetRenderPresetList.return_value = ['音频wav_32bit']
    project.GetCurrentTimeline.side_effect = [template, timeline, timeline]
    pool = project.GetMediaPool.return_value
    root = pool.GetRootFolder.return_value
    pool.GetCurrentFolder.return_value = root
    root.GetClipList.return_value = []
    resolve.GetMediaStorage.return_value.AddItemListToMediaPool.return_value = [media]
    media.GetClipProperty.side_effect = {'File Path':src, 'FPS':29.97}.__getitem__
    template.GetName.return_value = '低音量A'
    template.GetSetting.return_value = 29.97
    template.GetItemListInTrack.return_value = [clip]
    template.DuplicateTimeline.return_value = timeline
    template.GetTrackCount.side_effect = lambda kind: int(kind=='audio')
    for t in (template, timeline):
        t.GetTrackSubType.return_value = 'stereo'
        t.GetStartFrame.return_value = 500
    timeline.GetName.return_value = name
    timeline.GetTrackCount.return_value = 1
    timeline.GetEndFrame.return_value = 530
    timeline.GetItemListInTrack.return_value = [clip]
    pool.AppendToTimeline.return_value = [clip]
    clip.GetProperty.return_value = props
    clip.GetStart.return_value = 500
    clip.GetSourceStartFrame.return_value = 0
    clip.GetDuration.return_value = 30
    clip.GetMediaPoolItem.return_value = media
    old = dict(JobId='old')
    job = dict(JobId='new',TargetDir=folder,OutputFilename=name+'.wav',TimelineName=name,
               IsExportVideo=mismatch,IsExportAudio=True,MarkIn=500,MarkOut=529,
               AudioBitDepth=32,AudioSampleRate=48000,AudioCodec='ieeefloat',
               VideoFormat='Wave',RenderMode='Single clip',FrameRate='29.97')
    project.GetRenderJobList.side_effect = [[old], [old,job]]
    project.AddRenderJob.return_value = 'new'
    try:
        exec((PACKAGE/'submit.py').read_text(),env)
    except ValueError as error:
        assert mismatch and str(error)=='job mismatch'
        project.StartRendering.assert_not_called()
        return
    assert not mismatch
    project.StartRendering.assert_called_once_with(['new'],False)
    assert pool.AppendToTimeline.call_args.args[0][0]['startFrame']==0
    env.update(env['result'])
    for status in ('Rendering', 'Failed', 'Complete'):
        project.GetRenderJobStatus.return_value = dict(JobStatus=status,CompletionPercentage=100)
        exec((PACKAGE/'status.py').read_text(),env)
        assert env['result']['verified']==(status=='Complete')
    for fps in [24,25,30,60,23.976,29.97,59.94]:
        exact=Fraction(round(fps*1001),1001) if fps%1 else Fraction(fps)
        for rate in [44100,48000,96000]:
            for n in [1,1600,1601,1602,8007,8008,8009,48000,6535200,96000000]:
                assert env['frame_count'](n,rate,fps)==ceil(n*exact/rate)


def check_install(home):
    main = runpy.run_path(str(ROOT/'tools/sync_local.py'))['main']
    dest = home/'.codex'/'skills'/NAME
    dest.mkdir(parents=True)
    backup = dest/'SKILL.before-headsync.md'
    backup.write_text('rollback')
    with patch.object(Path,'home',return_value=home), patch.object(sys,'argv',['sync','--skill',NAME,'--apply']), patch('subprocess.run'):
        main()
        main()
        assert backup.read_text()=='rollback' and not (home/'.agents').exists()
        assert (dest/'submit.py').read_bytes()==(PACKAGE/'submit.py').read_bytes()
        assert len(list((home/'.local/share/chatcut-workflow-backups').iterdir()))==1
        (dest/'unknown').touch()
        try:
            main()
        except ValueError as error:
            assert 'local additions' in str(error)
        else:
            raise AssertionError('unreviewed local file accepted')


if __name__=='__main__':
    check_render()
    check_render(mismatch=True)
    with tempfile.TemporaryDirectory() as temp:
        check_install(Path(temp))
    print('voice: 210 timing cases, queue isolation, status and scoped installation passed')
