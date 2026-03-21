import { DragDropContext } from '@hello-pangea/dnd'
import { useBoard } from '@/context/BoardContext'
import KanbanColumn from './KanbanColumn'
import { KANBAN_COLUMNS } from '@/lib/constants'

export default function KanbanBoard({ onCardClick }) {
  const { columnProspects, moveProspect, loading } = useBoard()

  function handleDragEnd(result) {
    const { destination, source, draggableId } = result
    if (!destination) return
    if (destination.droppableId === source.droppableId && destination.index === source.index) return

    moveProspect(draggableId, destination.droppableId, destination.index)
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="w-6 h-6 border-2 border-brand-500 border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  return (
    <DragDropContext onDragEnd={handleDragEnd}>
      <div className="flex gap-3 p-4 h-full overflow-x-auto">
        {KANBAN_COLUMNS.map((col) => (
          <KanbanColumn
            key={col.id}
            column={col}
            prospects={columnProspects[col.id] || []}
            onCardClick={onCardClick}
          />
        ))}
      </div>
    </DragDropContext>
  )
}
