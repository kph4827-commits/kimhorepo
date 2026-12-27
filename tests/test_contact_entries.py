import unittest
from video_engine.duel_contact import contact_entries,duel_contacts,first_swept_contact

class ContactEntriesTests(unittest.TestCase):
    def test_separate_contacts(self):
        samples=[(i,(x,0),(0,0)) for i,x in enumerate((-3,0,1,3,-3))]
        events=contact_entries(samples,1.5)
        self.assertEqual(len(events),2)
        self.assertAlmostEqual(events[0].phase,.5)
        self.assertAlmostEqual(events[1].phase,3.25)
    def test_initial_and_invalid(self):
        self.assertEqual(len(contact_entries([(0,(0,0),(0,0)),(1,(0,0),(0,0))],1)),1)
        with self.assertRaises(ValueError):contact_entries([(1,(0,0),(0,0)),(1,(1,1),(0,0))],1)
    def test_duel_consistency(self):
        events=duel_contacts(640,360,True)
        self.assertEqual(events[0],first_swept_contact(640,360,True))
        self.assertTrue(all(a.phase<b.phase for a,b in zip(events,events[1:])))
