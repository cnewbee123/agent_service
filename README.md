# InsureGuide

保险条款问答演示：回答带现行条款出处，数字逐字核对，违规请求拒答。

## T01 本地启动

1. 复制 `.env.example` 为 `.env`，填入千问 AI 平台北京地域密钥。不要把密钥提交到仓库。
2. 启动服务：

```bash
docker compose up --build
```

3. 打开 http://localhost:15173 ，提问「长期健康保险产品的犹豫期不得少于多少天？」。API 映射在 http://localhost:18000 。
4. 打开引用抽屉，核对《健康保险管理办法》第十五条原文「不得少于15天」。

当前阶段检索为词法检索，页面会标明 `lexical_only`。完整混合检索在后续阶段交付。

## 测试

```bash
docker compose run --rm api pytest -q
```

## Non-goals

不推荐具体产品，不承诺理赔结果，不代填健康告知，不把征求意见稿或过期条款当作现行依据。
