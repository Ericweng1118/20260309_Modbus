const http = require('http');

const TARGET_HOST = '127.0.0.1';
const TARGET_PORT = 11434;
const LISTEN_PORT = 11435;

const server = http.createServer((req, res) => {
    console.log(`\n[${new Date().toLocaleTimeString()}] 📥 Cline 請求: ${req.url}`);

    // 強制關閉所有應用層超時
    req.setTimeout(0);
    res.setTimeout(0);

    const options = {
        hostname: TARGET_HOST,
        port: TARGET_PORT,
        path: req.url,
        method: req.method,
        headers: req.headers,
        timeout: 0
    };

    const proxyReq = http.request(options, (proxyRes) => {
        // 複製 Ollama 的所有 Header 給 Cline
        res.writeHead(proxyRes.statusCode, proxyRes.headers);

        proxyRes.on('data', (chunk) => {
            // 監控內容 (不影響轉發)
            const text = chunk.toString();
            if (text.includes('"content"')) {
                const match = text.match(/"content":"(.*?)"/);
                if (match) process.stdout.write(match[1].replace(/\\n/g, '\n'));
            }
            // 原封不動轉發，絕不添加任何空格或換行
            res.write(chunk);
        });

        proxyRes.on('end', () => {
            console.log('\n✅ 傳輸結束');
            res.end();
        });
    });

    proxyReq.on('error', (e) => {
        console.error('❌ 錯誤:', e.message);
        res.end();
    });

    req.pipe(proxyReq);
});

// 在伺服器層級禁用超時
server.timeout = 0;
server.keepAliveTimeout = 0;
server.headersTimeout = 0;

server.listen(LISTEN_PORT, '127.0.0.1', () => {
    console.log(`🚀 究極版 Proxy 啟動於 http://127.0.0.1:${LISTEN_PORT}`);
});