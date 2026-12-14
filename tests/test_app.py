import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
import httpx

import app


class AppTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app.app)
        self.addCleanup(self.client.close)

    def ask(self, question, doc='sample', generate=False):
        return self.client.post('/api/ask', json={'document_id': doc, 'question': question, 'generate': generate})

    def test_sample_and_citation(self):
        config = self.client.get('/api/config').json()
        self.assertEqual(config['sample']['pages'], 5)
        self.assertTrue(self.client.get('/sample.pdf').content.startswith(b'%PDF-'))
        result = self.ask('When are term fees due?').json()
        self.assertEqual(result['sources'][0]['page'], 3)
        self.assertIn('10th of the first month', result['answer'])
        self.assertEqual(result['answer'], result['sources'][0]['text'])

    def test_unsupported(self):
        result = self.ask('How much does the school bus cost per month?').json()
        self.assertEqual(result['status'], 'not_found')
        self.assertEqual(result['sources'], [])

    def test_upload_and_remove(self):
        r = self.client.post('/api/documents', content=app.SAMPLE.read_bytes(), headers={
            'Content-Type': 'application/pdf', 'X-Filename-Hex': 'My copy.pdf'.encode().hex()})
        self.assertEqual(r.status_code, 201)
        doc = r.json()
        self.assertEqual(doc['name'], 'My copy.pdf')
        self.assertNotEqual(doc['id'], 'sample')
        self.assertEqual(self.ask('How do I request planned leave?', doc['id']).json()['sources'][0]['page'], 4)
        self.assertEqual(self.ask('How do I request planned leave?', 'unknown-id').status_code, 404)
        self.assertTrue(self.client.delete('/api/documents/' + doc['id']).json()['ok'])
        self.assertEqual(self.ask('How do I request planned leave?', doc['id']).status_code, 404)

    def test_rejects_invalid_upload(self):
        r = self.client.post('/api/documents', content=b'not a PDF', headers={'Content-Type': 'application/pdf'})
        self.assertEqual(r.status_code, 422)
        too_big = self.client.post('/api/documents', content=b'', headers={
            'Content-Type': 'application/pdf', 'Content-Length': '9000000'})
        self.assertEqual(too_big.status_code, 413)

    def test_upload_can_be_disabled(self):
        with patch.object(app, 'ENABLE_UPLOADS', False):
            self.assertFalse(self.client.get('/api/config').json()['uploads'])
            r = self.client.post('/api/documents', content=app.SAMPLE.read_bytes(), headers={'Content-Type': 'application/pdf'})
            self.assertEqual(r.status_code, 403)

    def test_local_model_validation(self):
        with patch.object(app, 'MODEL', 'example-local-model'), patch.object(app, 'model_client') as mock_client:
            post = mock_client.return_value.__enter__.return_value.post
            request = httpx.Request('POST', 'http://127.0.0.1:11434/api/chat')
            post.return_value = httpx.Response(200, request=request, json={'message': {'content': '{"answer":"Term fees are due by the 10th.","pages":[3]}'}})
            result = self.ask('When are term fees due?', generate=True).json()
            self.assertEqual(result['mode'], 'generated')
            self.assertEqual(result['sources'][0]['page'], 3)
            post.return_value = httpx.Response(200, request=request, json={'message': {'content': '{"answer":"No valid citation.","pages":[999]}'}})
            result = self.ask('When are term fees due?', generate=True).json()
            self.assertEqual(result['mode'], 'extractive')
            self.assertIn('did not return', result['note'])
            post.side_effect = httpx.ConnectError('no daemon')
            self.assertEqual(self.ask('When are term fees due?', generate=True).json()['mode'], 'extractive')


if __name__ == '__main__':
    unittest.main()
