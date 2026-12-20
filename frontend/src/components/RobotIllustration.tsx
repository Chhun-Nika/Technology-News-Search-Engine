export function RobotIllustration() {
  return (
    <div className="robot-wrap" aria-hidden="true">
      <svg className="robot" viewBox="0 0 120 128">
        <path className="robot-line" d="M60 24V13" />
        <circle className="antenna-light" cx="60" cy="8" r="5" />
        <rect className="robot-body robot-side" x="5" y="53" width="14" height="25" rx="7" />
        <rect className="robot-body robot-side" x="101" y="53" width="14" height="25" rx="7" />
        <rect className="robot-body" x="14" y="27" width="92" height="65" rx="25" />
        <rect className="robot-white" x="24" y="37" width="72" height="45" rx="17" />
        <ellipse className="robot-eye" cx="43" cy="58" rx="4.5" ry="7" />
        <ellipse className="robot-eye" cx="77" cy="58" rx="4.5" ry="7" />
        <path className="robot-smile" d="M48 72c7 7 17 7 24 0" />
        <rect className="robot-body robot-torso" x="39" y="94" width="42" height="27" rx="12" />
        <circle className="chest-light" cx="60" cy="107.5" r="5" />
      </svg>
      <span className="robot-shadow" />
    </div>
  )
}
