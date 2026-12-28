import unittest
from video_engine.storyboard import Shot,ShotTimeline
class TimelineStream(unittest.TestCase):
    def test_stream_matches_random_access(self):
        timeline=ShotTimeline([Shot("one",.5,camera="high_angle"),Shot("two",1.5)])
        times=[0,.25,.5,.5,1.75,2,3]
        self.assertEqual(list(timeline.iter_at(iter(times))),[timeline.at(t) for t in times])
        with self.assertRaisesRegex(ValueError,"ordered"):list(timeline.iter_at([0,1,.5]))
