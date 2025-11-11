import React, { useEffect, useRef } from 'react';

interface LogEntry {
  timestamp: Date;
  level: 'info' | 'warning' | 'error' | 'success';
  message: string;
  step?: string;
}

interface LogsViewProps {
  logs: LogEntry[];
  autoScroll?: boolean;
}

const LogsView: React.FC<LogsViewProps> = ({ logs, autoScroll = true }) => {
  const logsEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (autoScroll) {
      logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [logs, autoScroll]);

  const getLevelIcon = (level: string) => {
    switch (level) {
      case 'info': return 'ℹ️';
      case 'warning': return '⚠️';
      case 'error': return '❌';
      case 'success': return '✅';
      default: return '•';
    }
  };

  return (
    <div className="logs-view">
      <div className="logs-header">
        <h3>Execution Logs</h3>
        <span className="logs-count">{logs.length} entries</span>
      </div>
      
      <div className="logs-container">
        {logs.length === 0 ? (
          <div className="logs-empty">No logs yet...</div>
        ) : (
          logs.map((log, idx) => (
            <div key={idx} className={`log-entry log-${log.level}`}>
              <span className="log-icon">{getLevelIcon(log.level)}</span>
              <span className="log-time">
                {log.timestamp.toLocaleTimeString()}
              </span>
              {log.step && (
                <span className="log-step">[{log.step}]</span>
              )}
              <span className="log-message">{log.message}</span>
            </div>
          ))
        )}
        <div ref={logsEndRef} />
      </div>
    </div>
  );
};

export default LogsView;
