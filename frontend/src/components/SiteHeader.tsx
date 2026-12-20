interface SiteHeaderProps {
  onHome: () => void
  theme: 'light' | 'dark'
  onThemeChange: (theme: 'light' | 'dark') => void
}

export function SiteHeader({ onHome, theme, onThemeChange }: SiteHeaderProps) {
  return (
    <header className="topbar">
      <a className="site-logo-link" href="#home" aria-label="TechNews home" onClick={(event) => { event.preventDefault(); onHome() }}>
        <span className="site-logo-frame" aria-hidden="true"><img className="site-logo" src="/images/logo.png" alt="" /></span>
        <span className="site-logo-name">TechNews</span>
      </a>
      <button
        type="button"
        className="theme-toggle"
        role="switch"
        aria-checked={theme === 'dark'}
        aria-label="Dark mode"
        onClick={() => onThemeChange(theme === 'dark' ? 'light' : 'dark')}
      >
        <span className="theme-toggle-label">{theme === 'dark' ? 'Dark' : 'Light'}</span>
        <span className="theme-toggle-knob" aria-hidden="true">
          {theme === 'dark' ? (
            <svg viewBox="0 0 24 24"><path d="M19.2 15.7A8.3 8.3 0 0 1 8.3 4.8a8.5 8.5 0 1 0 10.9 10.9Z" /><path d="m17.5 4 .5 1.5 1.5.5-1.5.5-.5 1.5L17 6.5l-1.5-.5 1.5-.5.5-1.5Zm3 5 .35 1.05 1.05.35-1.05.35L20.5 11.8l-.35-1.05-1.05-.35 1.05-.35L20.5 9Z" /></svg>
          ) : (
            <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="4" /><path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42" /></svg>
          )}
        </span>
      </button>
    </header>
  )
}
