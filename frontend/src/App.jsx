import { useState } from "react";

import {
  Plus,
  Search,
  MessageSquare,
  Settings,
  Moon,
  Sparkles,
  Send,
  Paperclip,
  Mic,
  ChevronDown,
  BookOpen,
  Code2,
  Database,
  Bot,
} from "lucide-react";

import "./App.css";

const API_BASE_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

function App() {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);

  // ================= SEND MESSAGE =================

  const sendMessage = async (question = input) => {
    if (!question.trim() || loading) return;

    const userQuestion = question.trim();

    // Add user's message to chat
    const userMessage = {
      role: "user",
      content: userQuestion,
    };

    setMessages((prev) => [...prev, userMessage]);

    // Clear input
    setInput("");

    // Start loading
    setLoading(true);

    try {
      // Send request to FastAPI
      const response = await fetch(`${API_BASE_URL}/ask`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: userQuestion,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `Server error (${response.status})`);
      }

      const data = await response.json();

      // Add AI response
      const assistantMessage = {
        role: "assistant",
        content: data.answer,
      };

      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error) {
      console.error("API Error:", error);

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: error.message ||
            "Sorry, I couldn't connect to the LearnAI server. Please make sure FastAPI is running.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  // ================= ENTER KEY =================

  const handleKeyDown = (e) => {
    if (e.key === "Enter") {
      sendMessage();
    }
  };

  // ================= SUGGESTION =================

  const handleSuggestion = (question) => {
    sendMessage(question);
  };

  return (
    <div className="app">

      {/* ================= SIDEBAR ================= */}

      <aside className="sidebar">

        <div className="brand">
          <div className="brand-icon">
            <Sparkles size={18} />
          </div>

          <span>LearnAI</span>
        </div>

        <button
          className="new-chat"
          onClick={() => {
            setMessages([]);
            setInput("");
          }}
        >
          <Plus size={18} />
          New Chat
        </button>

        <div className="search-box">
          <Search size={17} />
          <input placeholder="Search chats..." />
        </div>

        <div className="section-title">
          RECENT CHATS
        </div>

        <div className="chat-list">

          <div className="chat-item active">
            <MessageSquare size={16} />
            <span>Understanding Middleware</span>
          </div>

          <div className="chat-item">
            <MessageSquare size={16} />
            <span>RAG Basics</span>
          </div>

          <div className="chat-item">
            <MessageSquare size={16} />
            <span>React Hooks</span>
          </div>

          <div className="chat-item">
            <MessageSquare size={16} />
            <span>MongoDB CRUD</span>
          </div>

        </div>

        <div className="sidebar-bottom">

          <div className="sidebar-option">
            <Settings size={17} />
            Settings
          </div>

          <div className="sidebar-option">
            <Moon size={17} />
            Dark Mode

            <div className="toggle">
              <div className="toggle-circle"></div>
            </div>
          </div>

          <div className="profile">

            <div className="profile-avatar">
              P
            </div>

            <div className="profile-info">
              <strong>Pratiksha</strong>
              <span>Learning mode</span>
            </div>

            <ChevronDown size={16} />

          </div>

        </div>

      </aside>


      {/* ================= MAIN ================= */}

      <main className="main">

        {/* ================= HEADER ================= */}

        <header className="header">

          <div className="model-selector">

            <div className="ai-mini-icon">
              <Bot size={17} />
            </div>

            <div>
              <strong>LearnAI Assistant</strong>
              <span>RAG + DeepSeek</span>
            </div>

            <ChevronDown size={16} />

          </div>

          <div className="online-status">
            <span></span>
            Online
          </div>

        </header>


        {/* ================= CHAT AREA ================= */}

        <section className="chat-area">

          {/* ================= WELCOME ================= */}

          {messages.length === 0 && (

            <div className="welcome">

              <div className="hero-icon">
                <Sparkles size={28} />
              </div>

              <p className="eyebrow">
                YOUR AI LEARNING ASSISTANT
              </p>

              <h1>
                What do you want to
                <span> learn today?</span>
              </h1>

              <p className="welcome-text">
                Ask questions, understand concepts, and learn
                programming with your personal AI tutor.
              </p>

            </div>

          )}


          {/* ================= MESSAGES ================= */}

          {messages.length > 0 && (

            <div className="messages">

              {messages.map((message, index) => (

                <div
                  key={index}
                  className={`message ${
                    message.role === "user"
                      ? "user-message"
                      : "assistant-message"
                  }`}
                >

                  <div className="message-avatar">

                    {message.role === "user" ? (
                      "P"
                    ) : (
                      <Bot size={17} />
                    )}

                  </div>

                  <div className="message-content">

                    <div className="message-name">
                      {message.role === "user"
                        ? "You"
                        : "LearnAI"}
                    </div>

                    <div className="message-text">
                      {message.content}
                    </div>

                  </div>

                </div>

              ))}


              {/* ================= LOADING ================= */}

              {loading && (

                <div className="message assistant-message">

                  <div className="message-avatar">
                    <Bot size={17} />
                  </div>

                  <div className="message-content">

                    <div className="message-name">
                      LearnAI
                    </div>

                    <div className="typing">
                      <span></span>
                      <span></span>
                      <span></span>
                    </div>

                  </div>

                </div>

              )}

            </div>

          )}


          {/* ================= SUGGESTIONS ================= */}

          {messages.length === 0 && (

            <div className="suggestions">

              <button
                className="suggestion-card"
                onClick={() =>
                  handleSuggestion(
                    "What is middleware in Node.js?"
                  )
                }
              >

                <div className="suggestion-icon purple">
                  <Code2 size={20} />
                </div>

                <div>
                  <strong>Explain a concept</strong>
                  <span>
                    What is middleware in Node.js?
                  </span>
                </div>

              </button>


              <button
                className="suggestion-card"
                onClick={() =>
                  handleSuggestion(
                    "Explain useEffect simply"
                  )
                }
              >

                <div className="suggestion-icon blue">
                  <BookOpen size={20} />
                </div>

                <div>
                  <strong>Learn React</strong>
                  <span>
                    Explain useEffect simply
                  </span>
                </div>

              </button>


              <button
                className="suggestion-card"
                onClick={() =>
                  handleSuggestion(
                    "What is MongoDB CRUD?"
                  )
                }
              >

                <div className="suggestion-icon green">
                  <Database size={20} />
                </div>

                <div>
                  <strong>Practice databases</strong>
                  <span>
                    What is MongoDB CRUD?
                  </span>
                </div>

              </button>

            </div>

          )}


          {/* ================= INPUT ================= */}

          <div className="input-wrapper">

            <div className="input-box">

              <button className="icon-button">
                <Paperclip size={19} />
              </button>

              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask anything about programming..."
                disabled={loading}
              />

              <button className="icon-button">
                <Mic size={19} />
              </button>

              <button
                className="send-button"
                onClick={() => sendMessage()}
                disabled={loading || !input.trim()}
              >
                <Send size={18} />
              </button>

            </div>

            <p className="disclaimer">
              LearnAI can make mistakes. Check important information.
            </p>

          </div>

        </section>

      </main>

    </div>
  );
}

export default App;
