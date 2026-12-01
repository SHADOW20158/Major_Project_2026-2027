import { useState } from 'react'
import BrandMark from './BrandMark.jsx'
import './LandingPage.css'

function Arrow({ diagonal = false }) {
  return <span aria-hidden="true">{diagonal ? '↗' : '→'}</span>
}

export default function LandingPage({ onNavigateToDashboard }) {
  const [menuOpen, setMenuOpen] = useState(false)

  function openWorkspace() {
    onNavigateToDashboard?.()
  }

  return (
    <div className="landing-page">
      <header className="site-header">
        <a className="site-brand" href="#home" aria-label="CarePath home">
          <BrandMark size={34} />
          <span>CarePath <small>CDSS</small></span>
        </a>
        <button className="menu-toggle" type="button" aria-expanded={menuOpen} onClick={() => setMenuOpen(!menuOpen)}>
          {menuOpen ? 'Close' : 'Menu'}
        </button>
        <nav className={menuOpen ? 'site-nav is-open' : 'site-nav'} aria-label="Main navigation">
          <a href="#approach" onClick={() => setMenuOpen(false)}>Approach</a>
          <a href="#workflow" onClick={() => setMenuOpen(false)}>How it works</a>
          <a href="#project" onClick={() => setMenuOpen(false)}>Project notes</a>
          <button type="button" className="nav-workspace" onClick={openWorkspace}>Open workspace <Arrow /></button>
        </nav>
      </header>

      <main id="home">
        <section className="intro-section">
          <div className="intro-copy">
            <p className="eyebrow"><span className="eyebrow-rule" /> A student-built clinical decision support project</p>
            <h1>Good care starts with a <em>clearer picture.</em></h1>
            <p className="intro-lede">CarePath brings a patient’s reported symptoms and record history into one considered workspace, with a verifiable trail for each saved record.</p>
            <div className="intro-actions">
              <button type="button" className="primary-cta" onClick={openWorkspace}>Explore the workspace <Arrow /></button>
              <a className="quiet-link" href="#workflow">See the record journey <Arrow /></a>
            </div>
            <div className="intro-caption"><span className="caption-mark">01</span><span>Built around the record.<br />Designed for the people reviewing it.</span></div>
          </div>

          <div className="record-illustration" aria-label="Illustration showing how a record is saved and checked">
            <div className="illustration-topline"><span>THE RECORD JOURNEY</span><span className="illustration-index">01 — 03</span></div>
            <div className="paper-card">
              <div className="paper-heading"><span className="paper-mark"><BrandMark size={27} /></span><span><strong>Patient record</strong><small>Clinical workspace</small></span><span className="draft-label">LOCAL DEMO</span></div>
              <div className="paper-rule" />
              <div className="paper-row"><span className="paper-label">REPORTED</span><span>Symptoms &amp; notes</span></div>
              <div className="paper-lines"><i /><i /><i /></div>
              <div className="paper-rule paper-rule-short" />
              <div className="paper-row"><span className="paper-label">RECORD ID</span><span className="record-id">CP — 0001</span></div>
              <div className="fingerprint"><span className="fingerprint-icon">⌘</span><span><strong>SHA-256 fingerprint</strong><small>Stored with a linked ledger entry</small></span><span className="fingerprint-check">✓</span></div>
            </div>
            <div className="illustration-note"><span className="note-dot" /><span>Content stays in the database.<br />Only its fingerprint is chained.</span></div>
            <span className="illustration-stamp">CARE<br />WITH<br />CONTEXT</span>
          </div>
        </section>

        <section className="principles-strip" id="approach" aria-label="Design principles">
          <span className="strip-label">A practical foundation</span>
          <p>Keep the record readable.</p><p>Make changes detectable.</p><p>Leave clinical judgment with the clinician.</p>
        </section>

        <section className="workflow-section" id="workflow">
          <div className="section-heading">
            <div><p className="eyebrow"><span className="eyebrow-rule" /> ONE RECORD, THREE STEPS</p><h2>A small workflow,<br /><em>built to be understood.</em></h2></div>
            <p className="section-aside">The current prototype focuses on entering patient notes and checking that saved records still match their original fingerprint.</p>
          </div>
          <div className="workflow-grid">
            <article className="workflow-card"><span className="step-number">01</span><div className="step-icon note-icon">✎</div><h3>Capture the note</h3><p>Add a patient name and reported symptoms to the workspace.</p><span className="step-foot">A simple, reviewable record</span></article>
            <article className="workflow-card"><span className="step-number">02</span><div className="step-icon hash-icon">#</div><h3>Fingerprint the record</h3><p>The backend creates a SHA-256 hash from the saved name and symptoms.</p><span className="step-foot">No medical text goes on-chain</span></article>
            <article className="workflow-card"><span className="step-number">03</span><div className="step-icon link-icon">↗</div><h3>Check the trail</h3><p>Verify the saved record against the original entry in the local hash chain.</p><span className="step-foot">Tamper-evident in this demo</span></article>
          </div>
        </section>

        <section className="project-note" id="project">
          <div className="note-heading"><span className="note-spark">✳</span><div><p className="eyebrow">WHERE THE BUILD STANDS</p><h2>Honest progress<br />is part of good design.</h2></div></div>
          <div className="note-copy"><p>The patient workspace and local integrity ledger are connected. AI decision support and the Solidity contract are the next pieces to wire into the project.</p><button type="button" className="text-cta" onClick={openWorkspace}>See the working prototype <Arrow diagonal /></button></div>
          <div className="status-list"><div><span className="status-ready">✓</span><span>Patient records + local ledger</span><small>WORKING</small></div><div><span className="status-next">·</span><span>AI model integration</span><small>NEXT</small></div><div><span className="status-next">·</span><span>On-chain contract connection</span><small>NEXT</small></div></div>
        </section>
      </main>

      <footer className="site-footer"><a className="site-brand footer-brand" href="#home"><BrandMark size={27} /><span>CarePath <small>CDSS</small></span></a><span>Clinical decision support, with a human in the loop.</span><a href="#home" className="back-top">Back to top ↑</a></footer>
    </div>
  )
}
