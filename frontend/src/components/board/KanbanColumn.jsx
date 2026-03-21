import { Droppable } from '@hello-pangea/dnd'
import ProspectCard from './ProspectCard'

export default function KanbanColumn({ column, prospects, onCardClick }) {
  return (
    <div className="flex flex-col flex-shrink-0 w-64 xl:w-72">
      {/* Column header */}
      <div className="flex items-center justify-between mb-2 px-1">
        <h3 className="text-sm font-semibold text-slate-700">{column.label}</h3>
        <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${column.color}`}>
          {prospects.length}
        </span>
      </div>

      {/* Cards */}
      <Droppable droppableId={column.id}>
        {(provided, snapshot) => (
          <div
            ref={provided.innerRef}
            {...provided.droppableProps}
            className={`flex-1 kanban-scroll space-y-2 rounded-xl min-h-24 p-1 transition-colors ${
              snapshot.isDraggingOver ? 'bg-brand-50/50' : ''
            }`}
          >
            {prospects.map((prospect, index) => (
              <ProspectCard
                key={prospect.id}
                prospect={prospect}
                index={index}
                onClick={() => onCardClick(prospect)}
              />
            ))}
            {provided.placeholder}

            {prospects.length === 0 && !snapshot.isDraggingOver && (
              <div className="flex items-center justify-center h-16 rounded-lg border-2 border-dashed border-slate-200">
                <span className="text-xs text-slate-400">Drop here</span>
              </div>
            )}
          </div>
        )}
      </Droppable>
    </div>
  )
}
