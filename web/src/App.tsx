
import React, { useState } from 'react';
import './App.css';

function App() {
  const [message, setMessage] = useState('');
  const [chat, setChat] = useState<Array<{role: string, content: string}>>([]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!message.trim()) return;

    const userMessage = { role: 'user', content: message };
    setChat([...chat, userMessage]);
    setMessage('');

    // Call agent API (placeholder)
    try {
      const response = await fetch('/api/agent/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ task: message })
      });
      const data = await response.json();
      setChat(prev => [...prev, { role: 'assistant', content: data.result || 'Done' }]);
    } catch (err) {
      console.error('Agent error:', err);
      setChat(prev => [...prev, { role: 'assistant', content: 'Error executing task' }]);
    }
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>Web IDE Agent</h1>
      </header>
      <main>
        <div className="chat-container">
          {chat.map((msg, idx) => (
            <div key={idx} className={`message ${msg.role}`}>
              <strong>{msg.role}:</strong> {msg.content}
            </div>
          ))}
        </div>
        <form onSubmit={handleSubmit}>
          <input
            type="text"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="Describe your task..."
          />
          <button type="submit">Send</button>
        </form>
      </main>
    </div>
  );
}

export default App;
