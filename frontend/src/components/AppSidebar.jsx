import Icon from './Icon.jsx'

function AppSidebar() {
  return (
    <aside className="sidebar">
      <a className="brand" href="/" aria-label="Linkdesk home">
        <span className="brand-mark">
          <Icon name="link" size={19} strokeWidth={2.2} />
        </span>
        <span>linkdesk</span>
      </a>

      <nav aria-label="Main navigation">
        <p className="nav-label">WORKSPACE</p>
        <a className="nav-item active" href="#links" aria-current="page">
          <Icon name="grid" size={17} />
          <span>Links</span>
        </a>
        <a className="nav-item" href="#analytics">
          <Icon name="chart" size={17} />
          <span>Analytics</span>
        </a>
      </nav>

      <div className="sidebar-spacer" />

      <div className="workspace-profile">
        <div className="profile-avatar" aria-hidden="true">
          LD
        </div>
        <div className="profile-copy">
          <strong>Portfolio workspace</strong>
          <span>Personal plan</span>
        </div>
      </div>
    </aside>
  )
}

export default AppSidebar
