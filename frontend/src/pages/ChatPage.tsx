import { fetchEventSource } from "@microsoft/fetch-event-source";
import {
  Box,
  Button,
  Chip,
  Divider,
  Drawer,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { FormEvent, useMemo, useState } from "react";

type Citation = {
  title: string;
  clause_no: string;
  quote: string;
  version_label: string;
  effective_from: string;
  source_url: string;
};

type Sentence = {
  text: string;
  citations: Citation[];
};

const API = "";

export default function ChatPage() {
  const [question, setQuestion] = useState("长期健康保险产品的犹豫期不得少于多少天？");
  const [sentences, setSentences] = useState<Sentence[]>([]);
  const [answer, setAnswer] = useState("");
  const [mode, setMode] = useState("lexical_only");
  const [status, setStatus] = useState("等待提问");
  const [citations, setCitations] = useState<Citation[]>([]);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  const disclaimer = useMemo(
    () => "本回答基于库内公开条款整理，仅供参考，不构成投保建议；具体保障以保险合同及保险公司核定为准",
    [],
  );

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setSentences([]);
    setAnswer("");
    setCitations([]);
    setStatus("正在核对条款");
    const created = await fetch(`${API}/threads`, {
      method: "POST",
      headers: { "x-user-id": "1" },
    });
    const threadId = (await created.json()).data.id as string;
    await fetchEventSource(`${API}/threads/${threadId}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-user-id": "1" },
      body: JSON.stringify({ content: question }),
      onmessage(ev) {
        const payload = JSON.parse(ev.data);
        if (ev.event === "progress") {
          setStatus(payload.stage === "retrieve" ? "已检索现行条款" : "正在检查提问");
          if (payload.retrieval_mode) setMode(payload.retrieval_mode);
        }
        if (ev.event === "sentence") {
          setSentences((prev) => [...prev, payload]);
        }
        if (ev.event === "replace") {
          setSentences([{ text: payload.text, citations: payload.citations || [] }]);
          setStatus("终审未通过，已替换为安全说明");
        }
        if (ev.event === "done") {
          setAnswer(payload.answer);
          setCitations(payload.citations || []);
          setMode(payload.retrieval_mode || "lexical_only");
          setStatus("已完成");
          setBusy(false);
        }
      },
      onerror(err) {
        setBusy(false);
        setStatus("连接中断");
        throw err;
      },
    });
  }

  return (
    <Box sx={{ minHeight: "100vh", px: { xs: 2, md: 6 }, py: 4 }}>
      <Stack spacing={1} sx={{ maxWidth: 860, mx: "auto" }}>
        <Typography variant="h1" sx={{ fontSize: { xs: 32, md: 42 } }}>
          InsureGuide
        </Typography>
        <Typography color="text.secondary">
          只依据库内现行条款作答。涉及天数、比例和期限时，可打开引用核对原文。
        </Typography>
        <Stack direction="row" spacing={1}>
          <Chip label={`检索模式 ${mode}`} size="small" />
          <Chip label={status} size="small" variant="outlined" />
        </Stack>
        <Box
          component="form"
          onSubmit={onSubmit}
          sx={{ bgcolor: "background.paper", p: 2, border: "1px solid #c9d3ce" }}
        >
          <TextField
            label="提问"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            fullWidth
            multiline
            minRows={2}
          />
          <Button type="submit" variant="contained" disabled={busy} sx={{ mt: 2, minHeight: 44 }}>
            查阅条款
          </Button>
        </Box>
        <Box sx={{ bgcolor: "background.paper", p: 2, border: "1px solid #c9d3ce", minHeight: 220 }}>
          {sentences.length === 0 && !answer ? (
            <Typography color="text.secondary">提出一个条款问题后，合格句子会逐句出现。</Typography>
          ) : (
            <Stack spacing={1.5}>
              {(answer ? [{ text: answer, citations }] : sentences).map((item, index) => (
                <Box key={`${item.text}-${index}`}>
                  <Typography sx={{ whiteSpace: "pre-wrap", lineHeight: 1.7 }}>{item.text}</Typography>
                  {item.citations?.length ? (
                    <Button
                      size="small"
                      onClick={() => {
                        setCitations(item.citations);
                        setDrawerOpen(true);
                      }}
                    >
                      查看本句引用
                    </Button>
                  ) : null}
                </Box>
              ))}
            </Stack>
          )}
        </Box>
        <Typography variant="body2" color="text.secondary">
          {disclaimer}
        </Typography>
      </Stack>
      <Drawer anchor="right" open={drawerOpen} onClose={() => setDrawerOpen(false)}>
        <Box sx={{ width: { xs: 320, md: 420 }, p: 3 }}>
          <Typography variant="h6">条款出处</Typography>
          <Divider sx={{ my: 2 }} />
          <Stack spacing={2}>
            {citations.map((citation) => (
              <Box key={`${citation.title}-${citation.clause_no}`}>
                <Typography fontWeight={600}>
                  {citation.title} {citation.clause_no}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {citation.version_label} · 生效 {citation.effective_from}
                </Typography>
                <Typography sx={{ mt: 1, whiteSpace: "pre-wrap" }}>{citation.quote}</Typography>
                <Typography variant="body2" sx={{ mt: 1 }}>
                  <a href={citation.source_url} target="_blank" rel="noreferrer">
                    官方来源
                  </a>
                </Typography>
              </Box>
            ))}
          </Stack>
        </Box>
      </Drawer>
    </Box>
  );
}
