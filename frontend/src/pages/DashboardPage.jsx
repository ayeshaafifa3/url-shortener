import { lazy, Suspense, useCallback, useEffect, useState } from 'react'
import AppSidebar from '../components/AppSidebar.jsx'
import Icon from '../components/Icon.jsx'
import Toast from '../components/Toast.jsx'
import UrlForm from '../components/UrlForm.jsx'
import UrlList from '../components/UrlList.jsx'
import {
  createUrl,
  deleteUrl,
  getAnalytics,
  getUrlAnalytics,
  getUrls,
} from '../services/urls.js'

const AnalyticsCharts = lazy(() => import('../components/AnalyticsCharts.jsx'))
const UrlClickChart = lazy(() => import('../components/UrlClickChart.jsx'))

function getErrorMessage(error) {
  const detail = error.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join(' ')
  }
  if (error.code === 'ERR_NETWORK') {
    return 'Could not connect to the API. Make sure the backend is running.'
  }
  return 'Something went wrong. Please try again.'
}

function DashboardPage() {
  const [urls, setUrls] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [isAnalyticsLoading, setIsAnalyticsLoading] = useState(true)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isApiAvailable, setIsApiAvailable] = useState(false)
  const [loadError, setLoadError] = useState('')
  const [analyticsError, setAnalyticsError] = useState('')
  const [analytics, setAnalytics] = useState(null)
  const [formError, setFormError] = useState('')
  const [latestUrl, setLatestUrl] = useState(null)
  const [selectedUrl, setSelectedUrl] = useState(null)
  const [urlAnalytics, setUrlAnalytics] = useState(null)
  const [isUrlAnalyticsLoading, setIsUrlAnalyticsLoading] = useState(false)
  const [urlAnalyticsError, setUrlAnalyticsError] = useState('')
  const [toast, setToast] = useState('')

  const refreshUrls = useCallback(async (showLoading = true) => {
    if (showLoading) setIsLoading(true)
    if (showLoading) setLoadError('')
    const [urlsResult, analyticsResult] = await Promise.allSettled([
      getUrls(),
      getAnalytics(),
    ])
    if (urlsResult.status === 'fulfilled') {
      setUrls(urlsResult.value)
      setIsApiAvailable(true)
      setLoadError('')
    } else {
      setIsApiAvailable(false)
      setLoadError(getErrorMessage(urlsResult.reason))
    }
    if (analyticsResult.status === 'fulfilled') {
      setAnalytics(analyticsResult.value)
      setAnalyticsError('')
    } else {
      setAnalyticsError(getErrorMessage(analyticsResult.reason))
    }
    if (showLoading) {
      setIsLoading(false)
      setIsAnalyticsLoading(false)
    }
  }, [])

  useEffect(() => {
    let isCurrent = true
    Promise.allSettled([getUrls(), getAnalytics()])
      .then(([urlsResult, analyticsResult]) => {
        if (!isCurrent) return
        if (urlsResult.status === 'fulfilled') {
          setUrls(urlsResult.value)
          setIsApiAvailable(true)
        } else {
          setIsApiAvailable(false)
          setLoadError(getErrorMessage(urlsResult.reason))
        }
        if (analyticsResult.status === 'fulfilled') {
          setAnalytics(analyticsResult.value)
        } else {
          setAnalyticsError(getErrorMessage(analyticsResult.reason))
        }
      })
      .finally(() => {
        if (isCurrent) {
          setIsLoading(false)
          setIsAnalyticsLoading(false)
        }
      })

    return () => {
      isCurrent = false
    }
  }, [])

  useEffect(() => {
    if (!toast) return undefined
    const timeoutId = window.setTimeout(() => setToast(''), 2600)
    return () => window.clearTimeout(timeoutId)
  }, [toast])

  async function handleCreate(payload) {
    setIsSubmitting(true)
    setFormError('')
    try {
      const response = await createUrl(payload)
      setLatestUrl(response.data)
      setToast(
        response.status === 200
          ? 'That destination already had a short link.'
          : 'Your short link is ready.',
      )
      await refreshUrls(false)
      return true
    } catch (error) {
      setFormError(getErrorMessage(error))
      return false
    } finally {
      setIsSubmitting(false)
    }
  }

  async function handleCopy(value) {
    try {
      await navigator.clipboard.writeText(value)
      setToast('Short link copied to clipboard.')
    } catch {
      setToast('Clipboard access is unavailable in this browser.')
    }
  }

  async function handleDelete(url) {
    if (!window.confirm(`Delete the short link ${url.short_code}?`)) return
    try {
      await deleteUrl(url.short_code)
      setUrls((currentUrls) =>
        currentUrls.filter((currentUrl) => currentUrl.id !== url.id),
      )
      if (latestUrl?.id === url.id) setLatestUrl(null)
      await refreshUrls(false)
      setToast('Short link deleted.')
    } catch (error) {
      setLoadError(getErrorMessage(error))
    }
  }

  async function handleViewAnalytics(url) {
    setSelectedUrl(url)
    setUrlAnalytics(null)
    setUrlAnalyticsError('')
    setIsUrlAnalyticsLoading(true)
    try {
      setUrlAnalytics(await getUrlAnalytics(url.short_code))
    } catch (error) {
      setUrlAnalyticsError(getErrorMessage(error))
    } finally {
      setIsUrlAnalyticsLoading(false)
    }
  }

  return (
    <div className="app-shell">
      <AppSidebar />
      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumbs">
            <span>Workspace</span>
            <span aria-hidden="true">/</span>
            <strong>Links</strong>
          </div>
          <div className="topbar-status">
            <span
              className={`status-dot${isApiAvailable ? '' : ' offline'}`}
              aria-hidden="true"
            />
            {isApiAvailable ? 'API connected' : 'API not connected'}
          </div>
        </header>

        <div className="page-content">
          <section className="page-heading">
            <div>
              <p className="eyebrow">LINK MANAGEMENT</p>
              <h1>Your links, in one place.</h1>
              <p>Create, organize, and share cleaner links.</p>
            </div>
            <button
              className="refresh-button"
              type="button"
              onClick={() => refreshUrls()}
              disabled={isLoading}
            >
              <Icon name="refresh" size={15} />
              Refresh
            </button>
          </section>

          <section className="hero-card" aria-labelledby="shorten-heading">
            <div className="hero-copy">
              <h2 id="shorten-heading">Short links. More room to grow.</h2>
              <p>Turn a long URL into a link that is easy to share.</p>
            </div>
            <UrlForm
              onCreate={handleCreate}
              isSubmitting={isSubmitting}
              error={formError}
            />
            {latestUrl && (
              <div className="created-result">
                <div className="result-copy">
                  <span className="result-check">
                    <Icon name="check" size={15} strokeWidth={2.4} />
                  </span>
                  <div>
                    <span className="result-label">Your short link</span>
                    <a
                      className="result-link"
                      href={latestUrl.short_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      {latestUrl.short_url}
                    </a>
                  </div>
                </div>
                <div className="result-actions">
                  <button
                    className="result-copy-button"
                    type="button"
                    onClick={() => handleCopy(latestUrl.short_url)}
                  >
                    <Icon name="copy" size={14} />
                    Copy
                  </button>
                  <a
                    className="result-open"
                    href={latestUrl.short_url}
                    target="_blank"
                    rel="noreferrer"
                  >
                    Open
                    <Icon name="arrow" size={13} />
                  </a>
                </div>
              </div>
            )}
          </section>

          <section className="stat-grid" aria-label="Link overview">
            <div className="stat-card">
              <span className="stat-icon">
                <Icon name="link" size={19} />
              </span>
              <div>
                <span className="stat-label">Total links</span>
                <strong className="stat-value">
                  {isLoading ? '—' : (analytics?.total_urls ?? urls.length)}
                </strong>
                <span className="stat-note">Links in your workspace</span>
              </div>
            </div>
            <div className="stat-card">
              <span className="stat-icon neutral">
                <Icon name="chart" size={19} />
              </span>
              <div>
                <span className="stat-label">Total clicks</span>
                <strong className="stat-value">
                  {isAnalyticsLoading
                    ? '—'
                    : (analytics?.total_clicks ?? 0).toLocaleString()}
                </strong>
                <span className="stat-note">Across all shortened links</span>
              </div>
            </div>
          </section>

          <Suspense
            fallback={
              <div className="analytics-loading" role="status">
                Loading analytics charts...
              </div>
            }
          >
            <AnalyticsCharts
              analytics={analytics}
              error={analyticsError}
              isLoading={isAnalyticsLoading}
            />
          </Suspense>

          <UrlList
            urls={urls}
            isLoading={isLoading}
            loadError={loadError}
            onCopy={handleCopy}
            onDelete={handleDelete}
            onViewAnalytics={handleViewAnalytics}
          />
        </div>
      </main>
      {selectedUrl && (
        <div className="modal-layer">
          <button
            className="modal-backdrop"
            type="button"
            aria-label="Close URL analytics"
            onClick={() => setSelectedUrl(null)}
          />
          <section
            className="url-analytics-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="url-analytics-title"
          >
            <div className="modal-header">
              <div>
                <p className="eyebrow">LINK PERFORMANCE</p>
                <h2 id="url-analytics-title">/{selectedUrl.short_code}</h2>
                <a
                  className="modal-destination"
                  href={selectedUrl.original_url}
                  target="_blank"
                  rel="noreferrer"
                >
                  {selectedUrl.original_url}
                </a>
              </div>
              <button
                className="modal-close"
                type="button"
                onClick={() => setSelectedUrl(null)}
                aria-label="Close analytics"
              >
                ×
              </button>
            </div>
            {isUrlAnalyticsLoading ? (
              <div className="chart-empty">Loading link analytics...</div>
            ) : urlAnalyticsError ? (
              <div className="load-error" role="alert">
                {urlAnalyticsError}
              </div>
            ) : urlAnalytics ? (
              <>
                <div className="modal-click-total">
                  <span>Total clicks</span>
                  <strong>{urlAnalytics.click_count.toLocaleString()}</strong>
                </div>
                <div className="chart-area modal-chart">
                  <Suspense fallback={<div className="chart-empty">Loading chart...</div>}>
                    <UrlClickChart data={urlAnalytics.daily_clicks} />
                  </Suspense>
                </div>
                <div className="modal-dates">
                  <span>Created {new Date(urlAnalytics.created_at).toLocaleDateString()}</span>
                  <span>
                    {urlAnalytics.expires_at
                      ? `Expires ${new Date(urlAnalytics.expires_at).toLocaleDateString()}`
                      : 'No expiration'}
                  </span>
                </div>
              </>
            ) : null}
          </section>
        </div>
      )}
      <Toast message={toast} />
    </div>
  )
}

export default DashboardPage
