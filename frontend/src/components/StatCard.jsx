import React from 'react';

export default function StatCard({ title, value, subtext, icon: Icon, color = '#f472b6', badge }) {
  return (
    <div 
      className="stat-card"
      style={{
        backgroundImage: `radial-gradient(circle at top right, ${color}12 0%, transparent 65%)`
      }}
    >
      <div style={{ flex: 1, minWidth: 0 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.45rem' }}>
          <div className="stat-title">{title}</div>
          {badge && (
            <span 
              style={{
                fontSize: '0.68rem',
                fontWeight: 700,
                padding: '0.15rem 0.5rem',
                borderRadius: '9999px',
                background: `${color}18`,
                color: color,
                border: `1px solid ${color}33`,
                letterSpacing: '0.02em',
                whiteSpace: 'nowrap'
              }}
            >
              {badge}
            </span>
          )}
        </div>
        <div className="stat-value">{value}</div>
        {subtext && <div className="stat-subtext">{subtext}</div>}
      </div>
      <div 
        className="stat-icon" 
        style={{ 
          background: `${color}18`, 
          color: color,
          border: `1px solid ${color}33`,
          boxShadow: `0 4px 14px ${color}20`
        }}
      >
        <Icon size={22} />
      </div>
    </div>
  );
}
