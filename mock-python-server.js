const http = require('http');

const ok = (data) => JSON.stringify({ code: 1, msg: '\u6210\u529f', data });

const server = http.createServer((req, res) => {
  let body = '';
  req.on('data', (chunk) => { body += chunk; });
  req.on('end', () => {
    const path = req.url.split('?')[0];
    console.log('[mock]', req.method, req.url);
    res.setHeader('Content-Type', 'application/json; charset=utf-8');

    if (req.method === 'GET' && path === '/health') {
      res.end(ok({ status: 'UP' }));
    } else if (path === '/ai/chat') {
      setTimeout(() => res.end(ok({
        answer: 'Limit is the value a function approaches. [mock answer] ' + body.slice(0, 80),
        knowledgePoints: ['\u6781\u9650', '\u5bfc\u6570']
      })), 300);
    } else if (path === '/ai/qa-docs') {
      setTimeout(() => res.end(ok({
        answer: 'According to the document: Taylor expansion of e^x. [mock answer]',
        sources: [{ docId: 1, docName: 'gaoshu.pdf', page: 3, snippet: 'Taylor series snippet...' }],
        knowledgePoints: ['\u6cf0\u52d2\u5c55\u5f00']
      })), 300);
    } else if (path === '/doc/parse') {
      setTimeout(() => res.end(ok({
        docId: 999, title: 'parsed-title', summary: 'This document covers calculus basics. [mock]',
        knowledgePoints: ['\u6781\u9650', '\u5fae\u5206'], chunkCount: 42
      })), 500);
    } else if (path === '/doc/delete') {
      res.end(ok(null));
    } else if (path === '/generate/exercise') {
      setTimeout(() => res.end(ok([
        { no: 1, type: 'choice', question: 'lim(x->0) sin(x)/x = ?', options: ['0', '1', 'oo', 'undefined'], answer: '1', explanation: 'classic limit' },
        { no: 2, type: 'short_answer', question: 'State the mean value theorem.', options: null, answer: 'f(b)-f(a)=f\'(c)(b-a)', explanation: 'MVT' }
      ])), 300);
    } else if (path === '/generate/summary') {
      setTimeout(() => res.end(ok({ summary: 'Limit summary. [mock]', keyPoints: ['e-l', 'one-sided'] })), 300);
    } else if (path === '/generate/advice') {
      setTimeout(() => res.end(ok({
        advice: 'Focus on limits first. [mock]',
        plan: [{ step: 1, title: 'Review limit', detail: 'Do 20 problems', estimatedDays: 3 }]
      })), 300);
    } else {
      res.statusCode = 404;
      res.end(JSON.stringify({ code: 0, msg: 'not found', data: null }));
    }
  });
});

server.listen(8000, () => console.log('mock python on :8000'));
