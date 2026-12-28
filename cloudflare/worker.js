import { DurableObject } from 'cloudflare:workers';

// A stable name limits the initial test deployment to one API instance.
// MongoDB remains the durable store; container disks are disposable.
export class SplitLLMBot extends DurableObject {
  async fetch(request) {
    const container = this.ctx.container;
    if (!container.running) {
      const env = {};
      for (const [key, value] of Object.entries(this.env)) {
        if (typeof value === 'string') env[key] = value;
      }
      container.start({
        image: container.images.base,
        instance: 'basic',
        enableInternet: true,
        env: { ...env, PORT: '8080' },
      });
    }
    await container.setInactivityTimeout(10 * 60 * 1000);
    const port = container.getTcpPort(8080);
    // Retry only readiness, never a user's write: a lost response does not
    // mean a payment/expense failed to commit.
    const deadline = Date.now() + 60_000;
    while (true) {
      try {
        const ready = await port.fetch('http://container/ready', {
          signal: AbortSignal.timeout(5000),
        });
        await ready.body?.cancel();
        if (ready.ok) break;
      } catch { /* Container is still starting. */ }
      if (Date.now() >= deadline) {
        return Response.json({ detail: 'API is starting or unavailable' }, {
          status: 503, headers: { 'Retry-After': '10', 'Cache-Control': 'no-store' },
        });
      }
      await new Promise(resolve => setTimeout(resolve, 500));
    }
    return port.fetch(request);
  }
}

export default {
  fetch(request, env) {
    const path = new URL(request.url).pathname;
    if (path === '/ready' && request.method === 'GET') {
      return Response.json({ status: 'hosting configured', enabled: env.BOT_ENABLED === 'true' });
    }
    if (path !== '/telegram' || request.method !== 'POST') {
      return new Response('Not found', { status: 404 });
    }
    if (env.BOT_ENABLED !== 'true') {
      return new Response('Bot integration is not enabled', { status: 503 });
    }
    return env.BOT.getByName('bot').fetch(request);
  },
};
