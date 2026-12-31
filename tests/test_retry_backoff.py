import unittest
from unittest.mock import patch
from video_engine.checkpoint_movie import retry_checkpointed_movie,CheckpointMovieResult,RenderCancelled
from video_engine.encode import EncoderFailure
class BackoffTests(unittest.TestCase):
    def test_records_and_delay(self):
        with patch("video_engine.checkpoint_movie.make_checkpointed_movie",side_effect=[EncoderFailure("a"),EncoderFailure("b"),CheckpointMovieResult(4,4,0,256)]),patch("video_engine.checkpoint_movie.sleep") as sleep:
            r=retry_checkpointed_movie(None,"out","cache",retry_if=lambda e:True,max_attempts=3,backoff_seconds=.1)
            self.assertEqual([x.status for x in r.attempts],["encoder_failure","encoder_failure","completed"])
            self.assertEqual([x.backoff_seconds for x in r.attempts],[.1,.2,0])
            self.assertAlmostEqual(sum(c.args[0] for c in sleep.call_args_list),.3)
    def test_cancel_during_wait(self):
        flag=[]
        def cancel():return bool(flag)
        with patch("video_engine.checkpoint_movie.make_checkpointed_movie",side_effect=EncoderFailure("a")) as attempt,patch("video_engine.checkpoint_movie.sleep",side_effect=lambda _:flag.append(1)):
            with self.assertRaises(RenderCancelled):retry_checkpointed_movie(None,"out","db",retry_if=lambda e:True,backoff_seconds=.2,cancel_requested=cancel)
            self.assertEqual(attempt.call_count,1)
    def test_no_retry_validation(self):
        with self.assertRaises(ValueError):retry_checkpointed_movie(None,"out","db",retry_if=lambda e:True,backoff_seconds=6)
