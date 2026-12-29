import { useState } from 'react'
import Icon from './Icon.jsx'

function UrlForm({ onCreate, isSubmitting, error }) {
  const [originalUrl, setOriginalUrl] = useState('')
  const [customCode, setCustomCode] = useState('')
  const [expiresInDays, setExpiresInDays] = useState('')

  async function handleSubmit(event) {
    event.preventDefault()
    const payload = { original_url: originalUrl.trim() }
    if (customCode.trim()) {
      payload.custom_code = customCode.trim()
    }
    if (expiresInDays) {
      payload.expires_in_days = Number(expiresInDays)
    }

    const created = await onCreate(payload)
    if (created) {
      setOriginalUrl('')
      setCustomCode('')
      setExpiresInDays('')
    }
  }

  return (
    <form className="url-form" onSubmit={handleSubmit}>
      <div className="form-row">
        <div className="input-wrap">
          <Icon name="link" size={17} />
          <input
            id="original-url"
            className="url-input"
            type="url"
            name="original_url"
            value={originalUrl}
            onChange={(event) => setOriginalUrl(event.target.value)}
            placeholder="Paste a long URL to shorten"
            aria-label="URL to shorten"
            autoComplete="url"
            required
          />
        </div>
        <button
          className="shorten-button"
          type="submit"
          disabled={isSubmitting || !originalUrl.trim()}
        >
          {isSubmitting ? (
            <>
              <span className="button-spinner" aria-hidden="true" />
              Creating...
            </>
          ) : (
            <>
              <Icon name="plus" size={17} strokeWidth={2.2} />
              Shorten URL
            </>
          )}
        </button>
      </div>

      <div className="advanced-row">
        <label htmlFor="custom-code">Custom code</label>
        <input
          id="custom-code"
          className="custom-code-input"
          type="text"
          name="custom_code"
          value={customCode}
          onChange={(event) => setCustomCode(event.target.value)}
          placeholder="e.g. summerSale"
          maxLength={16}
          pattern="[A-Za-z0-9]+"
          title="Use 1–16 letters or numbers"
          autoComplete="off"
        />
        <label htmlFor="expires-in-days">Expires</label>
        <select
          id="expires-in-days"
          className="expiration-select"
          name="expires_in_days"
          value={expiresInDays}
          onChange={(event) => setExpiresInDays(event.target.value)}
        >
          <option value="">Never</option>
          <option value="1">In 1 day</option>
          <option value="7">In 7 days</option>
          <option value="30">In 30 days</option>
          <option value="90">In 90 days</option>
          <option value="365">In 365 days</option>
        </select>
      </div>
      <p className="form-hint">
        Use an HTTP or HTTPS link. Custom codes use letters and numbers; links
        expire after the selected period.
      </p>

      {error && (
        <div className="inline-error" role="alert">
          <Icon name="warning" size={16} />
          <span>{error}</span>
        </div>
      )}
    </form>
  )
}

export default UrlForm
