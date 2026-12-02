"""Boot the complete real Telegram handler stack without external services."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class StartupTests(unittest.TestCase):
    def test_fresh_database_and_handlers_initialize_with_real_dependencies(self):
        repo = Path(__file__).resolve().parents[1]
        env = dict(os.environ)
        env.update({
            "PYTHONPATH": str(repo), "BOT_TOKEN": "12345:TEST_TOKEN",
            "ADMIN_ID": "123456789", "XUI_API_URL": "", "XUI_BASE_PATH": "",
            "XUI_BEARER_TOKEN": "", "XUI_SUB_SERVER_URL": "", "XUI_SUB_PATH": "/sub/",
        })
        script = r"""
import sqlite3
from types import SimpleNamespace
from unittest.mock import patch
import speedybot
from speedybot import core, trial, ui
speedybot.install(core)
assert len(core.bot.message_handlers) > 10
assert len(core.bot.callback_query_handlers) > 10
assert core.main_menu().to_json()
assert ui.admin_menu().to_json()
db = sqlite3.connect('speedping.db')
assert db.execute('select count(*) from plans').fetchone()[0] > 0
assert db.execute("select value from settings where key='brand_name'").fetchone()
db.execute('insert into users(id, balance) values (222, 300000)')
category = db.execute('select category_id from plans where id=1').fetchone()[0]
db.commit()
db.close()
trial.recover_interrupted()

def message(uid, text=None):
    return SimpleNamespace(chat=SimpleNamespace(id=uid), from_user=SimpleNamespace(id=uid), text=text)

def click(uid, data):
    core.bot.process_new_callback_query([
        SimpleNamespace(data=data, id='callback', message=message(uid), from_user=SimpleNamespace(id=uid))
    ])

core.bot.threaded = False
core.update_db_setting('custom_service_names_enabled', '0')
with (
    patch.object(core.bot, 'send_message', side_effect=lambda uid, *a, **k: message(uid)) as send,
    patch.object(core.bot, 'answer_callback_query') as answer,
    patch.object(core, 'finalize_service_transaction') as finalize,
):
    click(222, 'fest:create')
    assert answer.call_args.kwargs['show_alert']
    click(core.ADMIN_ID, 'fest:admin')
    assert 'fest:create' in send.call_args.kwargs['reply_markup'].to_json()
    click(core.ADMIN_ID, 'fest:create')
    form = 'Launch\npercent 20\nfirst new\nnow\n7d\n100 1'
    core.bot.process_new_messages([message(core.ADMIN_ID, form)])
    assert 'Launch' in send.call_args.args[1]
    assert 'fest:set:1:0' in send.call_args.kwargs['reply_markup'].to_json()
    ui.send_category(222, 222, category)
    markup = send.call_args.kwargs['reply_markup'].to_json()
    assert 'walletbuy:1:200000' in markup and 'Launch' in send.call_args.args[1]
    click(core.ADMIN_ID, 'fest:set:1:0')
    click(222, 'walletbuy:1:200000')
    assert answer.call_args.kwargs['show_alert'] and core.get_user_balance(222) == 300000
    finalize.assert_not_called()
    click(core.ADMIN_ID, 'fest:set:1:1')
    click(222, 'walletbuy:1:200000')
    assert core.get_user_balance(222) == 100000
    finalize.assert_called_once()
print('startup ok')
"""
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run(
                [sys.executable, "-c", script], cwd=folder, env=env,
                capture_output=True, text=True, timeout=30,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("startup ok", result.stdout)


if __name__ == "__main__":
    unittest.main()
