from pathlib import Path
import json
import shutil
import subprocess
import tempfile
import unittest

from framecraft import native_delivery as delivery


class NativeDeliveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def subtitle(self, end='00:00:02,000'):
        path = self.root/'subtitles.srt'
        path.write_text(f'1\n00:00:00,000 --> {end}\nUn ejemplo.\n', encoding='utf-8')
        return path

    def test_subtitles_and_paths(self):
        self.assertEqual(delivery.srt_intervals(self.subtitle(), 3), [[0., 2.]])
        with self.assertRaises(ValueError):
            delivery.srt_intervals(self.subtitle('00:00:04,000'), 3)
        with self.assertRaises(ValueError):
            delivery.inside(self.root, '../outside')
        self.assertEqual(delivery.justified([[1, 2]], {'black':[{'start':.9,'end':2.1,'reason':'Fundido deliberado'}]}, 'black'), [])
        with self.assertRaises(ValueError):
            delivery.justified([[1,2]], {'black':[{'start':0,'end':4,'reason':''}]}, 'black')

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg requerido')
    def test_real_media_and_complete_package(self):
        final = self.root/'renders/final.mp4'
        final.parent.mkdir()
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=160x284:rate=24:duration=3',
                        '-f','lavfi','-i','sine=frequency=440:duration=3','-c:v','libx264','-c:a','aac',
                        '-threads','1','-pix_fmt','yuv420p',str(final)], check=True)
        metadata = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(final)]))
        self.subtitle()
        assets = [{'id':'clip','type':'video','path':'renders/final.mp4','source_tool':'fixture','scene_id':'s1','license':'original'}]
        edit = {'render_runtime':'ffmpeg'}
        report = delivery.inspect(self.root, final, metadata, 3, assets, edit)
        self.assertTrue(report['passed'], report)
        sha = delivery.checksum(final)
        frames = delivery.extract_review_frames(self.root, final, 3)
        observed = {'frame_paths':[x['path'] for x in frames[:4]]}
        delivery.verify_review_frames(self.root, observed, frames)
        (self.root/frames[0]['path']).write_bytes(b'changed')
        with self.assertRaises(ValueError):
            delivery.verify_review_frames(self.root, observed, frames)
        frames = delivery.extract_review_frames(self.root, final, 3)
        report['review_frames'] = frames
        artifacts = self.root/'artifacts'
        for name, value in {'render_report':{'metadata':{'framecraft_quality':report,'candidate_sha256':sha},'outputs':[{'duration_seconds':3}]},
                            'final_review':{'status':'pass','issues_found':[],'checks':{'visual_spotcheck':observed}},'creative_observations':{'test':'fixture'},
                            'script':{'title':'Un ejemplo','sections':[{'text':'Un texto de prueba.'}]},
                            'scene_plan':{'scenes':[]}, 'asset_manifest':{'assets':assets}, 'edit_decisions':edit}.items():
            delivery.save(artifacts/(name+'.json'), value)
        result = delivery.package(self.root, sha, {'currency':'USD','confirmed':0})
        self.assertEqual(result['video_sha256'], sha)
        self.assertTrue((self.root/'thumbnail.png').stat().st_size)
        for path, digest in result['files'].items():
            self.assertEqual(delivery.checksum(self.root/path), digest)
        # Same timing but different text invalidates the inspected subtitle.
        (self.root/'subtitles.srt').write_text('1\n00:00:00,000 --> 00:00:02,000\nOtro texto.\n')
        with self.assertRaises(ValueError):
            delivery.package(self.root, sha, {})
        self.assertFalse((self.root/'production-manifest.json').exists())
        self.assertFalse(delivery.inspect(self.root, final, metadata, 3,
                         assets+[{'id':'voice','type':'narration','path':'x'}],
                         {'metadata':{}})['errors'])
        (self.root/'subtitles.srt').unlink()
        self.assertFalse(delivery.inspect(self.root, final, metadata, 3,
                         assets+[{'id':'voice','type':'narration','path':'x'}], {})['passed'])

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg requerido')
    def test_black_and_silent_video_rejected(self):
        final = self.root/'bad.mp4'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=black:size=160x284:rate=24:duration=4',
                        '-f','lavfi','-i','anullsrc=r=48000:cl=mono','-t','4','-c:v','libx264','-c:a','aac',
                        '-threads','1',str(final)],check=True)
        metadata = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(final)]))
        result = delivery.inspect(self.root, final, metadata, 4, [], {})
        self.assertFalse(result['passed'])
        self.assertTrue(result['intervals']['black'], result)
        self.assertTrue(result['intervals']['silence'], result)
