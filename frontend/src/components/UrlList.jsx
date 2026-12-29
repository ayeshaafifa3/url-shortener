import { useMemo, useState } from 'react'
import Icon from './Icon.jsx'

function formatDate(value) {
  return new Intl.DateTimeFormat(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  }).format(new Date(value))
}

function expirationLabel(value) {
  if (!value) return 'No expiration'
  const expiresAt = new Date(value)
  return expiresAt <= new Date()
    ? `Expired ${formatDate(value)}`
    : `Expires ${formatDate(value)}`
}

function destinationLabel(value) {
  return value.replace(/^https?:\/\//, '')
}

function UrlList({
  urls,
  isLoading,
  loadError,
  onCopy,
  onDelete,
  onViewAnalytics,
}) {
  const [search, setSearch] = useState('')
  const filteredUrls = useMemo(() => {
    const query = search.trim().toLowerCase()
    if (!query) return urls
    return urls.filter(
      (url) =>
        url.original_url.toLowerCase().includes(query) ||
        url.short_code.toLowerCase().includes(query),
    )
  }, [search, urls])

  return (
    <section className="links-section" id="links">
      <div className="list-header">
        <div className="list-title">
          <h2>Your links</h2>
          <p>Manage, copy, and open your shortened URLs.</p>
        </div>
        <label className="search-wrap">
          <Icon name="search" size={15} />
          <input
            className="search-input"
            type="search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search links"
            aria-label="Search links"
          />
        </label>
      </div>

      {loadError && (
        <div className="load-error" role="alert">
          <Icon name="warning" size={17} />
          <span>{loadError}</span>
        </div>
      )}

      <div className="table-card">
        {isLoading ? (
          <div className="table-loading" role="status">
            Loading your links...
          </div>
        ) : filteredUrls.length === 0 ? (
          <div className="empty-state">
            <strong>{search ? 'No matching links' : 'No links yet'}</strong>
            <span>
              {search
                ? 'Try a different search.'
                : 'Shorten your first URL above to see it here.'}
            </span>
          </div>
        ) : (
          <table className="url-table">
            <thead>
              <tr>
                <th scope="col">Destination</th>
                <th scope="col">Short link</th>
                <th scope="col">Clicks</th>
                <th scope="col">Created</th>
                <th scope="col" aria-label="Actions" />
              </tr>
            </thead>
            <tbody>
              {filteredUrls.map((url) => (
                <tr key={url.id}>
                  <td className="destination-cell">
                    <a
                      className="destination-link"
                      href={url.original_url}
                      target="_blank"
                      rel="noreferrer"
                      title={url.original_url}
                    >
                      {destinationLabel(url.original_url)}
                    </a>
                    <span className="destination-subtitle">
                      {expirationLabel(url.expires_at)}
                    </span>
                  </td>
                  <td>
                    <a
                      className="short-link"
                      href={url.short_url}
                      target="_blank"
                      rel="noreferrer"
                      title={url.short_url}
                    >
                      {url.short_url}
                    </a>
                    <span className="code-label">
                      <Icon name="link" size={11} />
                      {url.short_code}
                    </span>
                  </td>
                  <td>{url.click_count.toLocaleString()}</td>
                  <td className="table-date">{formatDate(url.created_at)}</td>
                  <td>
                    <div className="row-actions">
                      <button
                        className="icon-button"
                        type="button"
                        onClick={() => onViewAnalytics(url)}
                        aria-label={`View analytics for ${url.short_code}`}
                        title="View analytics"
                      >
                        <Icon name="chart" size={15} />
                      </button>
                      <button
                        className="icon-button"
                        type="button"
                        onClick={() => onCopy(url.short_url)}
                        aria-label={`Copy ${url.short_url}`}
                        title="Copy short link"
                      >
                        <Icon name="copy" size={15} />
                      </button>
                      <button
                        className="delete-button"
                        type="button"
                        onClick={() => onDelete(url)}
                        aria-label={`Delete ${url.short_code}`}
                        title="Delete link"
                      >
                        <Icon name="trash" size={15} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        <div className="table-footer">
          <span>
            Showing {filteredUrls.length} of {urls.length} loaded links
          </span>
          <span className="footer-note">
            <Icon name="clock" size={12} />
            Click tracking is active
          </span>
        </div>
      </div>
    </section>
  )
}

export default UrlList
