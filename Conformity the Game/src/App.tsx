import { useEffect, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { surveyCategories } from './data/surveys'
import './App.css'

type Screen =
  | 'home' | 'board' | 'split' | 'crowd' | 'fast' | 'rebel'
  | 'results' | 'archive' | 'flock' | 'friends' | 'settings' | 'tutorial'

const splitChoices = [
  { left: 'Watermelon', right: 'Pineapple', popular: 'left' as const },
  { left: 'Cats', right: 'Dogs', popular: 'right' as const },
  { left: 'Beach', right: 'Mountains', popular: 'left' as const },
]

const fastPrompts = [
  'Name a pizza topping.',
  'Name a breakfast food.',
  'Name an office supply.',
  'Name a red fruit.',
  'Name a winter activity.',
]

const crowdOptions = ['Morning', 'Lunch', 'Dinner', 'Late night']
const crowdActual = [18, 52, 24, 6]

function normalize(value: string) {
  return value.toLowerCase().replace(/[^a-z0-9 ]/g, '').replace(/\s+/g, ' ').trim()
}

function readNumber(key: string, fallback: number) {
  const saved = Number(localStorage.getItem(key))
  return Number.isFinite(saved) ? saved : fallback
}

function getLocalDateKey(date = new Date()) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function hashDate(dateKey: string) {
  let hash = 2166136261
  for (const character of dateKey) {
    hash ^= character.charCodeAt(0)
    hash = Math.imul(hash, 16777619)
  }
  return hash >>> 0
}

const allPrompts = surveyCategories.flatMap((category, categoryIndex) =>
  category.boards.map((prompt, promptIndex) => ({ categoryIndex, promptIndex, prompt })),
)

function getDailyPrompt(dateKey: string) {
  const index = hashDate(dateKey) % allPrompts.length
  return allPrompts[index]
}

function App() {
  const [screen, setScreen] = useState<Screen>('home')
  const [playMode, setPlayMode] = useState<'daily' | 'pack' | 'unlimited'>('daily')
  const [dateKey, setDateKey] = useState(() => getLocalDateKey())
  const [activePackIndex, setActivePackIndex] = useState(0)
  const [activePromptIndex, setActivePromptIndex] = useState(0)
  const [guess, setGuess] = useState('')
  const [revealed, setRevealed] = useState<number[]>([])
  const [strikes, setStrikes] = useState(0)
  const [score, setScore] = useState(0)
  const [streak, setStreak] = useState(0)
  const [message, setMessage] = useState('The crowd is ready. Be painfully predictable.')
  const [splitIndex, setSplitIndex] = useState(0)
  const [splitScore, setSplitScore] = useState(0)
  const [sliders, setSliders] = useState([25, 25, 25, 25])
  const [crowdScore, setCrowdScore] = useState(0)
  const [fastIndex, setFastIndex] = useState(0)
  const [fastAnswers, setFastAnswers] = useState<string[]>([])
  const [fastTime, setFastTime] = useState(30)
  const [rebelAnswer, setRebelAnswer] = useState('')
  const [rebelScore, setRebelScore] = useState(0)
  const [normality, setNormality] = useState(() => readNumber('conformity-normality', 68))
  const [streakDays, setStreakDays] = useState(() => readNumber('conformity-streak', 7))
  const [animated, setAnimated] = useState(() => localStorage.getItem('conformity-animated') !== 'false')

  const dailySelection = getDailyPrompt(dateKey)
  const board = playMode === 'daily'
    ? dailySelection.prompt
    : surveyCategories[activePackIndex].boards[activePromptIndex]
  const dateLabel = new Intl.DateTimeFormat(undefined, {
    month: 'short',
    day: 'numeric',
  }).format(new Date(`${dateKey}T12:00:00`))

  useEffect(() => {
    if (screen !== 'fast') return
    if (fastTime <= 0) {
      setScreen('results')
      return
    }
    const timer = window.setTimeout(() => setFastTime((time) => time - 1), 1000)
    return () => window.clearTimeout(timer)
  }, [screen, fastTime])

  useEffect(() => {
    localStorage.setItem('conformity-normality', String(normality))
  }, [normality])

  useEffect(() => {
    localStorage.setItem('conformity-streak', String(streakDays))
  }, [streakDays])

  useEffect(() => {
    localStorage.setItem('conformity-animated', String(animated))
  }, [animated])

  useEffect(() => {
    const now = new Date()
    const nextMidnight = new Date(
      now.getFullYear(),
      now.getMonth(),
      now.getDate() + 1,
      0,
      0,
      1,
    )
    const timeout = window.setTimeout(() => {
      setDateKey(getLocalDateKey())
    }, nextMidnight.getTime() - now.getTime())

    return () => window.clearTimeout(timeout)
  }, [dateKey])

  const startGame = () => {
    setPlayMode('daily')
    setActivePackIndex(dailySelection.categoryIndex)
    setActivePromptIndex(dailySelection.promptIndex)
    setScreen('board')
    setGuess('')
    setRevealed([])
    setStrikes(0)
    setScore(0)
    setStreak(0)
    setSplitIndex(0)
    setSplitScore(0)
    setSliders([25, 25, 25, 25])
    setCrowdScore(0)
    setFastIndex(0)
    setFastAnswers([])
    setFastTime(30)
    setRebelAnswer('')
    setRebelScore(0)
    setMessage('The crowd is ready. Be painfully predictable.')
  }

  const startUnlimited = () => {
    const selection = allPrompts[Math.floor(Math.random() * allPrompts.length)]
    setPlayMode('unlimited')
    setActivePackIndex(selection.categoryIndex)
    setActivePromptIndex(selection.promptIndex)
    setScreen('board')
    setGuess('')
    setRevealed([])
    setStrikes(0)
    setScore(0)
    setStreak(0)
    setMessage('Unlimited mode: the board has no daily lock.')
  }

  const startArchiveDay = (daysAgo: number) => {
    const date = new Date()
    date.setDate(date.getDate() - daysAgo)
    const archivedKey = getLocalDateKey(date)
    const selection = getDailyPrompt(archivedKey)
    setDateKey(archivedKey)
    setPlayMode('daily')
    setActivePackIndex(selection.categoryIndex)
    setActivePromptIndex(selection.promptIndex)
    setScreen('board')
    setGuess('')
    setRevealed([])
    setStrikes(0)
    setScore(0)
    setStreak(0)
    setMessage(`Replay from ${archivedKey}.`)
  }

  const handleBoardSubmit = (event: FormEvent) => {
    event.preventDefault()
    const cleaned = normalize(guess)
    if (!cleaned) return

    const answerIndex = board.answers.findIndex((answer) =>
      answer.aliases.some((alias) => normalize(alias) === cleaned),
    )

    if (answerIndex >= 0 && !revealed.includes(answerIndex)) {
      const answer = board.answers[answerIndex]
      const earned = Math.round(answer.points * (streak >= 2 ? 1.25 : 1))
      setRevealed((current) => [...current, answerIndex])
      setScore((current) => current + earned)
      setStreak((current) => current + 1)
      setMessage(answerIndex === 0 ? 'Ding! The flock says exactly the basic thing.' : 'Ding! That is on the board.')
    } else if (answerIndex >= 0) {
      setMessage('Already on the board. The crowd can only adore you once.')
    } else {
      const nextStrikes = strikes + 1
      setStrikes(nextStrikes)
      setStreak(0)
      setMessage(nextStrikes >= 3 ? 'Last Chance. One brave guess for half points.' : 'Buzzer. Bold. Wrong, but bold.')
    }
    setGuess('')
  }

  const peek = () => {
    if (revealed.length < board.answers.length) {
      setMessage(`The ${board.answers[0].name} slot is glowing. Start at the top. -15`)
      setScore((current) => Math.max(0, current - 15))
    }
  }

  const chooseSplit = (choice: 'left' | 'right') => {
    const choiceData = splitChoices[splitIndex]
    if (choice === choiceData.popular) {
      setSplitScore((current) => current + 10)
      setMessage('Correct. Beautifully ordinary.')
    } else {
      setMessage('The crowd zigged. You zagged.')
    }

    if (splitIndex === splitChoices.length - 1) {
      window.setTimeout(() => setScreen('crowd'), 550)
    } else {
      setSplitIndex((current) => current + 1)
    }
  }

  const updateSlider = (index: number, value: number) => {
    setSliders((current) => current.map((item, itemIndex) => itemIndex === index ? value : item))
  }

  const submitCrowd = () => {
    const difference = sliders.reduce((total, value, index) => total + Math.abs(value - crowdActual[index]), 0)
    const earned = Math.max(0, 100 - difference)
    setCrowdScore(earned)
    setScreen('fast')
  }

  const submitFastAnswer = (event: FormEvent) => {
    event.preventDefault()
    const cleaned = guess.trim()
    if (!cleaned) return
    setFastAnswers((current) => [...current, cleaned])
    setGuess('')
    if (fastIndex === fastPrompts.length - 1) {
      setScore((current) => current + 100)
      setNormality((current) => Math.min(100, current + 4))
      setStreakDays((current) => current + 1)
      setScreen('rebel')
    } else {
      setFastIndex((current) => current + 1)
    }
  }

  const finishRebel = (event: FormEvent) => {
    event.preventDefault()
    setRebelScore(rebelAnswer.toLowerCase().trim() === 'salt' ? 70 : 20)
    setNormality((current) => Math.max(0, current - 10))
    setScreen('results')
  }

  const share = async () => {
    const text = `CONFORMITY • 72%\n${revealed.map((_, index) => index < revealed.length ? '🟩' : '⬛').join('')}\nMy Normality: ${normality}\nTry today’s flock.`
    if (navigator.share) {
      await navigator.share({ title: 'My Conformity result', text })
    } else {
      await navigator.clipboard.writeText(text)
      setMessage('Share card copied to your clipboard.')
    }
  }

  const menuScreen = (title: string, children: ReactNode) => (
    <section className="menu-screen">
      <button className="back-button" onClick={() => setScreen('home')}>← DAILY DIVE</button>
      <p className="eyebrow">CONFORMITY</p>
      <h2>{title}</h2>
      {children}
    </section>
  )

  return (
    <main className={`app-shell ${animated ? '' : 'no-motion'}`}>
      <header className="topbar">
        <button className="brand" onClick={() => setScreen('home')} aria-label="Go to main menu">
          <span className="brand-mark">C</span>
          <span>CONFORMITY</span>
        </button>
        <div className="daily-chip">
          <span>DAILY FLOCK</span>
          <strong>{dateLabel}</strong>
        </div>
      </header>

      {screen === 'home' && (
        <section className="home-screen">
          <div className="hero-copy">
            <p className="eyebrow">{playMode === 'daily' ? "TODAY'S DEMO CROWD" : 'DEMO CROWD'}</p>
            <h1>Be basic.<br /><em>Be brilliant.</em></h1>
            <p className="lede">Say what {board.crowd} said. The crowd rewards predictable.</p>
            <p className="data-note">Real public survey board: {board.sourceName}. {board.statisticLabel}.</p>
            <button className="primary-button" onClick={startGame}>PLAY DAILY DIVE</button>
            <button className="text-button" onClick={() => setScreen('tutorial')}>HOW TO PLAY</button>
          </div>

          <div className="stage">
            <div className="spotlight spotlight-left" />
            <div className="spotlight spotlight-right" />
            <div className="sheep" aria-label="Sheep host">
              <div className="fluff">••••••••</div>
              <div className="sheep-face">
                <span className="eye left-eye" /><span className="eye right-eye" /><span className="muzzle">•</span>
              </div>
            </div>
            <div className="host-caption">
              <span className="host-name">BAXTER</span>
              <p>{message}</p>
            </div>
          </div>
        </section>
      )}

      {screen === 'board' && (
        <section className="game-screen">
          <div className="round-header">
            <div>
              <p className="eyebrow">THE BOARD / ROUND 1</p>
              <h2>{board.prompt}</h2>
              <p className="crowd-line">Survey: {board.crowd}</p>
              <a className="source-link" href={board.sourceUrl} target="_blank" rel="noreferrer">
                Source: {board.sourceName} — {board.statisticLabel}
              </a>
            </div>
            <div className="score-box"><span>SCORE</span><strong>{score}</strong></div>
          </div>

          <div className="board-layout">
            <div className="board">
              {board.answers.map((answer, index) => {
                const isRevealed = revealed.includes(index)
                return (
                  <div className={`answer-slot ${isRevealed ? 'revealed' : ''}`} key={answer.name}>
                    <span className="rank">{index + 1}</span>
                    <span className="answer-name">{isRevealed ? answer.name : '?????'}</span>
                    <span className="answer-stat">{isRevealed ? `${answer.percent}%` : 'HIDDEN'}</span>
                  </div>
                )
              })}
            </div>

            <aside className="game-sidebar">
              <div className="host-mini">
                <div className="mini-sheep">B</div>
                <div><span>THE HOST</span><p>{message}</p></div>
              </div>
              <div className="strikes" aria-label={`${strikes} strikes`}>
                {[0, 1, 2].map((item) => (
                  <span className={item < strikes ? 'strike active' : 'strike'} key={item}>X</span>
                ))}
              </div>
              <form onSubmit={handleBoardSubmit} className="guess-form">
                <label htmlFor="answer">YOUR ANSWER</label>
                <div>
                  <input id="answer" value={guess} onChange={(event) => setGuess(event.target.value)} placeholder="Type the obvious thing..." autoComplete="off" />
                  <button type="submit">LOCK IN</button>
                </div>
              </form>
              <div className="board-actions">
                <button type="button" onClick={peek}>PEEK -15</button>
                <button type="button" className="next-button" onClick={() => setScreen('split')}>NEXT ROUND</button>
              </div>
            </aside>
          </div>
        </section>
      )}

      {screen === 'split' && (
        <section className="split-screen">
          <p className="eyebrow">SPLIT DECISION / {splitIndex + 1} OF {splitChoices.length}</p>
          <h2>Which one did the crowd choose?</h2>
          <div className="split-options">
            <button onClick={() => chooseSplit('left')}><span>A</span>{splitChoices[splitIndex].left}</button>
            <div className="or">OR</div>
            <button onClick={() => chooseSplit('right')}><span>B</span>{splitChoices[splitIndex].right}</button>
          </div>
          <p className="split-message">{message}</p>
        </section>
      )}

      {screen === 'crowd' && (
        <section className="crowd-screen">
          <p className="eyebrow">GUESS THE CROWD</p>
          <h2>What time do people eat their main meal?</h2>
          <p className="crowd-copy">Allocate 100% across all four answers.</p>
          <div className="slider-grid">
            {crowdOptions.map((option, index) => (
              <label key={option}>
                <span><strong>{option}</strong><b>{sliders[index]}%</b></span>
                <input type="range" min="0" max="100" value={sliders[index]} onChange={(event) => updateSlider(index, Number(event.target.value))} />
              </label>
            ))}
          </div>
          <button className="primary-button" onClick={submitCrowd}>LOCK PREDICTION</button>
        </section>
      )}

      {screen === 'fast' && (
        <section className="fast-screen">
          <div className="timer"><span>FAST MONEY</span><strong>{fastTime}</strong></div>
          <p className="eyebrow">ONE ANSWER / {fastIndex + 1} OF 5</p>
          <h2>{fastPrompts[fastIndex]}</h2>
          <form onSubmit={submitFastAnswer}>
            <input value={guess} onChange={(event) => setGuess(event.target.value)} placeholder="Your fastest answer..." autoComplete="off" autoFocus />
            <button type="submit">LOCK IN</button>
          </form>
          <div className="fast-answers">{fastAnswers.map((answer, index) => <span key={`${answer}-${index}`}>{answer}</span>)}</div>
        </section>
      )}

      {screen === 'rebel' && (
        <section className="rebel-screen">
          <div className="siren">REBEL ROUND</div>
          <p className="eyebrow">THE RULES HAVE FLIPPED</p>
          <h2>Name a seasoning people use the least.</h2>
          <p>Rarest valid answer wins. Your Rebel Rating is separate.</p>
          <form onSubmit={finishRebel}>
            <input value={rebelAnswer} onChange={(event) => setRebelAnswer(event.target.value)} placeholder="Take the weird path..." autoComplete="off" />
            <button type="submit">GO REBEL</button>
          </form>
        </section>
      )}

      {screen === 'results' && (
        <section className="results-screen">
          <p className="eyebrow">TODAY'S VERDICT</p>
          <div className="result-ring"><strong>{normality}</strong><span>NORMALITY</span></div>
          <h2>{normality >= 70 ? 'Hive Mind' : 'Black Sheep'}<br />status achieved.</h2>
          <div className="result-stats">
            <div><span>FLOCK SCORE</span><strong>{score + splitScore + crowdScore}</strong></div>
            <div><span>PERCENTILE</span><strong>72%</strong></div>
            <div><span>REBEL RATING</span><strong>{rebelScore}</strong></div>
          </div>
          <div className="share-row" aria-label="Today's spoiler-free result">
            {[0, 1, 2, 3, 4].map((item) => (
              <span className={item < revealed.length ? 'ding' : 'miss'} key={item}>{item < revealed.length ? '+' : 'X'}</span>
            ))}
          </div>
          <div className="result-actions">
            <button className="primary-button" onClick={share}>SHARE RESULT</button>
            <button className="text-button" onClick={startGame}>PLAY AGAIN</button>
          </div>
        </section>
      )}

      {screen === 'archive' && menuScreen('The Archive', (
        <div className="card-grid">
          {[1, 2, 3, 4].map((daysAgo) => {
            const date = new Date()
            date.setDate(date.getDate() - daysAgo)
            const archivedKey = getLocalDateKey(date)
            const archivedSelection = getDailyPrompt(archivedKey)
            const label = new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric' }).format(date)
            return (
            <button className="content-card" onClick={() => startArchiveDay(daysAgo)} key={archivedKey}>
              <span>{label}</span>
              <strong>{surveyCategories[archivedSelection.categoryIndex].name}</strong>
              <small>{archivedSelection.prompt.prompt}</small>
            </button>
            )
          })}
        </div>
      ))}

      {screen === 'flock' && menuScreen('My Flock', (
        <div className="profile-grid">
          <div className="profile-sheep">
            <div className="fluffy-avatar">•••</div>
            <strong>{normality >= 90 ? 'Perfect Conformist' : normality >= 70 ? 'Hive Mind' : 'Flock Member'}</strong>
          </div>
          <div className="profile-stats">
            <div><span>NORMALITY</span><strong>{normality}</strong></div>
            <div><span>STREAK</span><strong>{streakDays} days</strong></div>
            <div><span>BADGES</span><strong>3</strong></div>
          </div>
        </div>
      ))}

      {screen === 'friends' && menuScreen('Friends', (
        <div className="friend-list">
          {[
            ['Maya', '94', 'Hive Mind'],
            ['Jordan', '81', 'Flock Member'],
            ['Sam', '48', 'Stray'],
          ].map(([name, scoreValue, tier]) => (
            <button className="friend-row" key={name}>
              <span className="friend-avatar">{name[0]}</span>
              <strong>{name}</strong><span>{tier}</span><b>{scoreValue}</b>
            </button>
          ))}
        </div>
      ))}

      {screen === 'settings' && menuScreen('Settings', (
        <div className="settings-list">
          <label><span><strong>Animated stage</strong><small>Moving spotlight and effects</small></span><input type="checkbox" checked={animated} onChange={(event) => setAnimated(event.target.checked)} /></label>
          <label><span><strong>Reduced motion</strong><small>Turn off decorative movement</small></span><input type="checkbox" checked={!animated} onChange={(event) => setAnimated(!event.target.checked)} /></label>
        </div>
      ))}

      {screen === 'tutorial' && menuScreen('How to Play', (
        <div className="tutorial-list">
          <div><span>1</span><p><strong>Think ordinary.</strong> Match the most popular answers to reveal the board.</p></div>
          <div><span>2</span><p><strong>Predict the flock.</strong> Split Decision and Guess the Crowd test your instinct.</p></div>
          <div><span>3</span><p><strong>Share the result.</strong> Compare with friends without revealing answers.</p></div>
          <button className="primary-button" onClick={startGame}>TRY PRACTICE BOARD</button>
        </div>
      ))}

      <nav className="bottom-nav" aria-label="Main navigation">
        <button onClick={() => setScreen('home')}>DAILY</button>
        <button onClick={startUnlimited}>UNLIMITED</button>
        <button onClick={() => setScreen('archive')}>ARCHIVE</button>
        <button onClick={() => setScreen('flock')}>MY FLOCK</button>
        <button onClick={() => setScreen('friends')}>FRIENDS</button>
        <button onClick={() => setScreen('tutorial')}>HOW TO</button>
      </nav>
    </main>
  )
}

export default App
