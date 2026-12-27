import React from "react";
import ReactDOM from "react-dom/client";
import { CssBaseline, ThemeProvider, createTheme } from "@mui/material";
import ChatPage from "./pages/ChatPage";

const theme = createTheme({
  palette: {
    mode: "light",
    background: { default: "#e7eef2", paper: "#f7f4ee" },
    primary: { main: "#1f4d45" },
    text: { primary: "#1c2421", secondary: "#4d5b56" },
  },
  typography: {
    fontFamily: '"Source Sans 3", "Noto Sans SC", sans-serif',
    h1: { fontFamily: '"Noto Serif SC", serif', fontWeight: 700 },
  },
  shape: { borderRadius: 4 },
});

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <ChatPage />
    </ThemeProvider>
  </React.StrictMode>,
);
