"""python -m unittest -v"""
import unittest
import tempfile
from pathlib import Path
from sound import convert,pcm
from experiment import distance,S


class AudioTests(unittest.TestCase):
    def test_error_rate(self):
        self.assertEqual(distance('one two three','one two three'),0)
        self.assertEqual(distance('one two three','one three'),1)
        self.assertEqual(distance('one two','one four two'),1)
        self.assertEqual(distance('one two','one three'),1)

    def test_flac(self):
        for name in ['voice','melody','noise']:
            with self.subTest(sample=name), tempfile.TemporaryDirectory() as temp:
                dest=Path(temp)/'out.flac'
                src=S/(name+'.wav')
                dest.write_bytes(convert(src.read_bytes(),'flac',128))
                self.assertEqual(pcm(src),pcm(dest))

    def test_outputs(self):
        src=S/'melody.wav'
        for fmt in ['wav','opus','mp3','m4a']:
            with self.subTest(format=fmt), tempfile.TemporaryDirectory() as temp:
                dest=Path(temp)/('out.'+fmt)
                dest.write_bytes(convert(src.read_bytes(),fmt,128))
                self.assertLessEqual(abs(len(pcm(dest))-len(pcm(src))),4096)
                if fmt=='mp3':
                    self.assertNotEqual(pcm(dest),pcm(src))

    def test_speech(self):
        text=convert((S/'renew.wav').read_bytes(),'txt',128).decode()
        self.assertIn('renew',text)

    def test_reject_unknown_format(self):
        with self.assertRaises(ValueError):
            convert(b'abc','other',128)

    def test_reject_bad_rate(self):
        with self.assertRaises(ValueError):
            convert(b'abc','mp3',20000)


if __name__=='__main__':
    unittest.main()
