"""Exercise the documented startup command without local data or public requests."""
import http.client
import json
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import closing, contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ServeCommandTests(unittest.TestCase):
    def test_invalid_startup_options_show_instructions_without_a_traceback(self):
        for flags in (['--port','0'],['--port','65536'],['--port','letters'],
                      ['--check-updates-hours','169'],['--state-price-check-seconds','4']):
            with self.subTest(flags=flags):
                run = subprocess.run([sys.executable, str(ROOT/'src/serve.py'), *flags],
                                     capture_output=True, text=True, timeout=10)
                self.assertEqual(run.returncode, 2)
                self.assertIn('usage:', run.stderr)
                self.assertNotIn('Traceback', run.stderr)

    @contextmanager
    def running_command(self, command, port):
        process = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        stdout = stderr = ''
        try:
            deadline = time.monotonic()+10
            while True:
                self.assertIsNone(process.poll(), 'Server exited before becoming available')
                try:
                    with closing(http.client.HTTPConnection('127.0.0.1',port,timeout=.5)) as client:
                        client.request('GET','/api/status'); response=client.getresponse()
                        state=json.loads(response.read()); self.assertEqual(response.status,200)
                    break
                except (OSError,http.client.HTTPException):
                    if time.monotonic()>=deadline:self.fail('Documented startup did not serve local status within ten seconds')
                    time.sleep(.05)
            yield process, state
        finally:
            process.terminate()
            try: stdout,stderr=process.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill();stdout,stderr=process.communicate(timeout=5)
                self.fail('Release-check process did not stop')
        self.assertIn(f'http://127.0.0.1:{port}',stdout)
        self.assertIn('Keep this terminal open.',stdout)
        self.assertNotIn('Traceback',stderr)

    def test_documented_command_starts_with_empty_paths_and_handles_an_occupied_port(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with closing(socket.socket()) as reserved:
                reserved.bind(('127.0.0.1',0)); port = reserved.getsockname()[1]
            command = [sys.executable, '-u', str(ROOT/'src/serve.py'), '--port',str(port)]
            for flag,name in [('reports-dir','reports'),('snapshot-dir','snapshots'),('history-dir','history'),
                              ('rates-dir','rates'),('hmda-file','missing.csv'),('local-rates-dir','local-rates'),('retr-dir','state-prices')]:
                command.extend(['--'+flag,str(root/name)])
            with self.running_command(command, port) as (process,state):
                self.assertEqual(state['automatic_updates'], {'enabled':False})
                self.assertTrue(all(item['state']=='missing' for item in state['datasets']))
                occupied = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=10)
                self.assertEqual(occupied.returncode,1)
                self.assertIn('Could not start the local app:', occupied.stderr)
                self.assertNotIn('Traceback', occupied.stderr)
                self.assertIsNone(process.poll(), 'Occupied-port check stopped the original server')
            # Exclusive ownership must also permit an ordinary stop/restart on the same port.
            with self.running_command(command, port) as (_,state):
                self.assertEqual(state['automatic_updates'], {'enabled':False})
                self.assertTrue(all(item['state']=='missing' for item in state['datasets']))
            self.assertEqual(list(root.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
