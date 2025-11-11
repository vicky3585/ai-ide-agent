import React from 'react';

interface SettingsPanelProps {
  extendedThinking: boolean;
  localFirst: boolean;
  autoFix: boolean;
  onToggleExtendedThinking: (value: boolean) => void;
  onToggleLocalFirst: (value: boolean) => void;
  onToggleAutoFix: (value: boolean) => void;
}

const SettingsPanel: React.FC<SettingsPanelProps> = ({
  extendedThinking,
  localFirst,
  autoFix,
  onToggleExtendedThinking,
  onToggleLocalFirst,
  onToggleAutoFix
}) => {
  return (
    <div className="settings-panel">
      <h3>Settings</h3>
      
      <div className="setting-item">
        <label className="setting-label">
          <input
            type="checkbox"
            checked={extendedThinking}
            onChange={(e) => onToggleExtendedThinking(e.target.checked)}
            className="setting-checkbox"
          />
          <span className="setting-name">Extended Thinking</span>
        </label>
        <div className="setting-description">
          Show detailed reasoning and planning steps
        </div>
      </div>

      <div className="setting-item">
        <label className="setting-label">
          <input
            type="checkbox"
            checked={localFirst}
            onChange={(e) => onToggleLocalFirst(e.target.checked)}
            className="setting-checkbox"
          />
          <span className="setting-name">Local-First Mode</span>
        </label>
        <div className="setting-description">
          Use local vLLM model, fallback to cloud only if needed
        </div>
      </div>

      <div className="setting-item">
        <label className="setting-label">
          <input
            type="checkbox"
            checked={autoFix}
            onChange={(e) => onToggleAutoFix(e.target.checked)}
            className="setting-checkbox"
          />
          <span className="setting-name">Auto-Fix Loop</span>
        </label>
        <div className="setting-description">
          Automatically generate tests and fix failures
        </div>
      </div>
    </div>
  );
};

export default SettingsPanel;
