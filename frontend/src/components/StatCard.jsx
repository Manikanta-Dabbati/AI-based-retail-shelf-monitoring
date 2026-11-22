import React from 'react';

export default function StatCard({ title, value, subtext, icon: Icon, color = '#3b82f6' }) {
  return (
    <div className="stat-card">
      <div>
        <div className="stat-title">{title}</div>
        <div className="stat-value">{value}</div>
        {subtext && <div className="stat-subtext">{subtext}</div>}
      </div>
      <div 
        className="stat-icon" 
        style={{ 
          background: `${color}18`, 
          color: color,
          border: `1px solid ${color}33`
        }}
      >
        <Icon size={22} />
      </div>
    </div>
  );
}
