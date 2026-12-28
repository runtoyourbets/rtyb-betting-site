"""Telegram cards (Chris, Dec 28): a picture and its caption, to the channel or to Chris only."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import telegram_post as T  # noqa: E402


class Card(unittest.TestCase):
    def run_main(self, *args):
        calls = []
        with mock.patch.object(T, 'api', lambda m, p, token=None: calls.append((m, p)) or {'message_id': 1, 'username': 'b'}), \
                mock.patch.object(T, 'log_post'), mock.patch.object(sys, 'argv', ['x', *args]):
            T.main()
        return calls[-1]

    def test_card_goes_to_the_channel_and_review_to_chris(self):
        m, p = self.run_main('--photo', 'https://x/y.jpg', '--text', 'hi')
        self.assertEqual((m, p['chat_id'], p['photo'], p['caption']), ('sendPhoto', T.CHANNEL, 'https://x/y.jpg', 'hi'))
        m, p = self.run_main('--photo', 'https://x/y.jpg', '--text', 'hi', '--review')
        self.assertNotEqual(p['chat_id'], T.CHANNEL)
        self.assertEqual(self.run_main('--text', 'words')[0], 'sendMessage')

    def test_line_breaks_from_githubs_one_line_form(self):
        self.assertEqual(self.run_main('--photo', 'https://x/y.jpg', '--text', 'a\\n\\nb')[1]['caption'], 'a\n\nb')

    def test_long_caption_and_local_file_stop(self):
        for a in (('https://x/y.jpg', 'a' * 1025), ('card.jpg', 'a')):
            with self.assertRaises(SystemExit):
                self.run_main('--photo', a[0], '--text', a[1])


if __name__ == '__main__':
    unittest.main()
