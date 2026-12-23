import test, { after } from 'node:test'
import assert from 'node:assert/strict'
import { createServer } from 'vite'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'

const vite = await createServer({ configFile: false, esbuild: { jsx: 'automatic' }, optimizeDeps: { noDiscovery: true },
  server: { middlewareMode: true, hmr: false } })
after(() => vite.close())
const { streamChat, sourcePdfUrl } = await vite.ssrLoadModule('/src/lib/api.js')

test('Unit status, PDF hints and web references render independently', async () => {
  const { default: Message } = await vite.ssrLoadModule('/src/components/Message.jsx')
  const message = {
    role: 'assistant', content: 'Doanh thu [1] và bối cảnh [W1]',
    units: ['FULL', 'PARTIAL'].map((status, i) => ({
      id: i, label: 'Mục ' + i, status, location_only: i === 1, period: { label: '2026-Q3' },
    })),
    citations: [{ number: 1, chunk_id: 'a', document_id: 'doc_test', file_name: 'FPT.pdf', page: 7, location_only: true }],
    webSources: [{ title: 'External source', url: 'https://example.org' }],
  }
  const html = renderToStaticMarkup(createElement(Message, { message }))
  assert.match(html, /Đã xác nhận 1\/2 mục/)
  assert.match(html, /Chỉ gợi ý trang/)
  assert.match(html, /pdf#page=7/)
  assert.match(html, /External source/)
})

test('Composer hides Web controls for every provider', async () => {
  const { default: Composer } = await vite.ssrLoadModule('/src/components/Composer.jsx')
  for (const id of ['openai', 'gemini', 'demo', 'ollama']) {
    const provider = { id, available: true, name: id }
    const html = renderToStaticMarkup(createElement(Composer, { selectedProvider: provider, providerId: id,
      providers: [provider], value: '', documentCount: 1, sgstr: true }))
    assert.doesNotMatch(html, /Web ·|Tra cứu web/)
    assert.match(html, /SG-STR/)
  }
})

for (const webSearch of ['auto', 'on', 'off']) {
  test('Chat SSE and payload ' + webSearch, async (t) => {
    const events = [{ type: 'citations', items: [{ page: 7 }] },
      { type: 'chunk', content: 'Lợi nhuận quý III' },
      ...(webSearch === 'off' ? [] : [{ type: 'web_sources', items: [{ title: 'Nguồn' }] }]),
      { type: 'done' }]
    const bytes = new TextEncoder().encode(events.map(event => 'data: ' + JSON.stringify(event)).join('\r\n\r\n'))
    t.mock.method(globalThis, 'fetch', async (url, request) => {
      assert.ok(url.endsWith('/api/chat/stream'))
      const body = JSON.parse(request.body)
      assert.deepEqual(body.messages, [{ role: 'user', content: 'FPT' }])
      assert.equal(body.web_search, 'auto')
      assert.deepEqual(body.document_ids, ['doc_test'])
      assert.equal(body.sgstr, false)
      return new Response(new ReadableStream({ start(controller) {
        for (let i = 0; i < bytes.length; i++) controller.enqueue(bytes.slice(i, i+1))
        controller.close()
      }}))
    })
    const received = []
    await streamChat({ messages: [{ role: 'user', content: 'FPT', privateNote: 'hidden' }],
      documentIds: ['doc_test'], webSearch, sgstr: false, onEvent: e => received.push(e) })
    assert.deepEqual(received, events)
  })
}

test('PDF links point at the requested page', () => {
  assert.ok(sourcePdfUrl('doc_test', 7).endsWith('/api/documents/doc_test/pdf#page=7'))
})

test('HTTP error detail reaches caller', async t => {
  t.mock.method(globalThis, 'fetch', async () => Response.json({ detail: 'Sai cấu hình' }, { status: 422 }))
  await assert.rejects(streamChat({ messages: [] }), /Sai cấu hình/)
})
