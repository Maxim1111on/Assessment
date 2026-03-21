export default function BoardTabs({ activeBoard, onBoardChange, isAdmin, userBoard }) {
  const tabs = [
    { id: 'max', label: "Max's Board" },
    { id: 'kathya', label: "Kathya's Board" },
  ]

  return (
    <div className="flex items-center gap-0.5 bg-slate-100 rounded-lg p-0.5">
      {tabs.map((tab) => {
        const disabled = !isAdmin && userBoard && userBoard !== tab.id
        return (
          <button
            key={tab.id}
            onClick={() => !disabled && onBoardChange(tab.id)}
            disabled={disabled}
            className={`px-4 py-1.5 text-sm font-medium rounded-md transition-all ${
              activeBoard === tab.id
                ? 'bg-white text-slate-900 shadow-sm'
                : disabled
                ? 'text-slate-300 cursor-not-allowed'
                : 'text-slate-500 hover:text-slate-700'
            }`}
          >
            {tab.label}
          </button>
        )
      })}
    </div>
  )
}
