import { EmergencyCard } from "@/components/cards/EmergencyCard";
import { GrievanceDraftCard } from "@/components/cards/GrievanceDraftCard";
import { HospitalsCard } from "@/components/cards/HospitalsCard";
import { MemorySuggestionCard } from "@/components/cards/MemorySuggestionCard";
import { TaskAddedCard } from "@/components/cards/TaskAddedCard";
import type { Card, Tab } from "@/lib/types";

export type CardActions = {
  onNavigate: (tab: Tab) => void;
  onSaveMemory: (content: string) => Promise<boolean>;
};

function CardView({ card, actions }: { card: Card; actions: CardActions }) {
  switch (card.type) {
    case "emergency":
      return <EmergencyCard card={card} />;
    case "hospitals":
      return <HospitalsCard card={card} />;
    case "task_added":
      return <TaskAddedCard card={card} onOpenJourney={() => actions.onNavigate("journey")} />;
    case "grievance_draft":
      return <GrievanceDraftCard draft={card.draft} />;
    case "memory_suggestion":
      return <MemorySuggestionCard card={card} onSave={actions.onSaveMemory} />;
  }
}

export function CardList({ cards, actions }: { cards: Card[]; actions: CardActions }) {
  if (cards.length === 0) return null;
  return (
    <div className="space-y-3">
      {cards.map((card, index) => (
        <CardView key={`${card.type}-${index}`} card={card} actions={actions} />
      ))}
    </div>
  );
}
