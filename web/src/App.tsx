import React, { useState, useEffect } from 'react';
import './App.css';
import ChatPane from './components/ChatPane';
import LogsView from './components/LogsView';
import SnapshotsView from './components/SnapshotsView';
import SettingsPanel from './components/SettingsPanel';

interface Message {
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: Date;
  streaming?: boolean;
}

interface LogEntry {
  timestamp: Date;
  level: 'info' | 'warning' | 'error' | 'success';
  message: string;
  step?: string;
}

interface Snapshot {
  id: string;
  name: string;
  timestamp: Date;
  description: string;
  state?: any;
}

function App() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [snapshots, setSnapshots] = useState<Snapshot[]>([]);
  const [currentSnapshotId, setCurrentSnapshotId] = useState<string | undefined>();
  const [isLoading, setIsLoading] = useState(false);
  
  // Settings
  const [extendedThinking, setExtendedThinking] = useState(true);
  const [localFirst, setLocalFirst] = useState(false);
  const [autoFix, setAutoFix] = useState(true);
  
  // Active view
  const [activeView, setActiveView] = useState<'chat' | 'logs' | 'snapshots'>('chat');

  // Load snapshots on mount
  useEffect(() => {
    loadSnapshots();
  }, []);

  const loadSnapshots = async () => {
    try {
      const response = await fetch('/api/snapshots');
      if (response.ok) {
        const data = await response.json();
        setSnapshots(data.snapshots || []);
      }
    } catch (error) {
      console.error('Failed to load snapshots:', error);
    }
  };

  const handleSendMessage = async (message: string) => {
    // Add user message
    const userMessage: Message = {
      role: 'user',
      content: message,
      timestamp: new Date()
    };
    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);

    // Add log entry
    addLog('info', `User: ${message}`);

    try {
      // Call agent API
      const response = await fetch('/api/agent/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          task: message,
          user_id: 1,
          auto_fix_enabled: autoFix,
          require_approval: false,  // For demo
          context: {
            extended_thinking: extendedThinking,
            local_first: localFirst
          }
        })
      });

      if (!response.ok) {
        throw new Error(`API error: ${response.status}`);
      }

      const data = await response.json();
      const runId = data.run_id;

      // Stream results via SSE
      await streamAgentResponse(runId);

      // Final assistant message
      const assistantMessage: Message = {
        role: 'assistant',
        content: data.result || 'Task completed',
        timestamp: new Date()
      };
      setMessages(prev => [...prev, assistantMessage]);
      addLog('success', 'Task completed');

    } catch (error) {
      console.error('Agent error:', error);
      const errorMessage: Message = {
        role: 'assistant',
        content: `Error: ${error instanceof Error ? error.message : 'Unknown error'}`,
        timestamp: new Date()
      };
      setMessages(prev => [...prev, errorMessage]);
      addLog('error', `Error: ${error instanceof Error ? error.message : 'Unknown error'}`);
    } finally {
      setIsLoading(false);
    }
  };

  const streamAgentResponse = async (runId: string) => {
    return new Promise((resolve, reject) => {
      const eventSource = new EventSource(`/api/agent/stream/${runId}`);
      
      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          
          if (data.error) {
            addLog('error', data.error);
            eventSource.close();
            reject(new Error(data.error));
            return;
          }

          if (data.type === 'message') {
            addLog('info', data.content, data.step);
          } else if (data.type === 'result') {
            eventSource.close();
            resolve(data);
          }
        } catch (error) {
          console.error('SSE parse error:', error);
        }
      };

      eventSource.onerror = (error) => {
        console.error('SSE error:', error);
        eventSource.close();
        reject(error);
      };

      // Timeout after 5 minutes
      setTimeout(() => {
        eventSource.close();
        resolve({ status: 'timeout' });
      }, 300000);
    });
  };

  const addLog = (level: LogEntry['level'], message: string, step?: string) => {
    setLogs(prev => [...prev, {
      timestamp: new Date(),
      level,
      message,
      step
    }]);
  };

  const handleCreateSnapshot = async (name: string, description: string) => {
    try {
      const response = await fetch('/api/snapshots', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, description, user_id: 1 })
      });

      if (response.ok) {
        const data = await response.json();
        addLog('success', `Checkpoint created: ${name}`);
        await loadSnapshots();
      } else {
        throw new Error('Failed to create checkpoint');
      }
    } catch (error) {
      addLog('error', `Failed to create checkpoint: ${error}`);
    }
  };

  const handleRestoreSnapshot = async (snapshotId: string) => {
    try {
      const response = await fetch(`/api/snapshots/${snapshotId}/restore`, {
        method: 'POST'
      });

      if (response.ok) {
        addLog('success', 'Checkpoint restored');
        setCurrentSnapshotId(snapshotId);
      } else {
        throw new Error('Failed to restore checkpoint');
      }
    } catch (error) {
      addLog('error', `Failed to restore checkpoint: ${error}`);
    }
  };

  const handleDeleteSnapshot = async (snapshotId: string) => {
    try {
      const response = await fetch(`/api/snapshots/${snapshotId}`, {
        method: 'DELETE'
      });

      if (response.ok) {
        addLog('info', 'Checkpoint deleted');
        await loadSnapshots();
      } else {
        throw new Error('Failed to delete checkpoint');
      }
    } catch (error) {
      addLog('error', `Failed to delete checkpoint: ${error}`);
    }
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>🤖 Web IDE Agent</h1>
        <div className="header-status">
          {localFirst && <span className="status-badge">Local-First</span>}
          {autoFix && <span className="status-badge">Auto-Fix</span>}
        </div>
      </header>

      <div className="app-container">
        <aside className="sidebar">
          <SettingsPanel
            extendedThinking={extendedThinking}
            localFirst={localFirst}
            autoFix={autoFix}
            onToggleExtendedThinking={setExtendedThinking}
            onToggleLocalFirst={setLocalFirst}
            onToggleAutoFix={setAutoFix}
          />
        </aside>

        <main className="main-content">
          <div className="view-tabs">
            <button
              className={`tab ${activeView === 'chat' ? 'active' : ''}`}
              onClick={() => setActiveView('chat')}
            >
              💬 Chat
            </button>
            <button
              className={`tab ${activeView === 'logs' ? 'active' : ''}`}
              onClick={() => setActiveView('logs')}
            >
              📋 Logs ({logs.length})
            </button>
            <button
              className={`tab ${activeView === 'snapshots' ? 'active' : ''}`}
              onClick={() => setActiveView('snapshots')}
            >
              📸 Checkpoints ({snapshots.length})
            </button>
          </div>

          <div className="view-content">
            {activeView === 'chat' && (
              <ChatPane
                messages={messages}
                onSendMessage={handleSendMessage}
                isLoading={isLoading}
              />
            )}
            {activeView === 'logs' && (
              <LogsView logs={logs} />
            )}
            {activeView === 'snapshots' && (
              <SnapshotsView
                snapshots={snapshots}
                currentSnapshotId={currentSnapshotId}
                onRestore={handleRestoreSnapshot}
                onCreate={handleCreateSnapshot}
                onDelete={handleDeleteSnapshot}
              />
            )}
          </div>
        </main>
      </div>
    </div>
  );
}

export default App;
