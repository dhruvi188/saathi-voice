"use client";

import { useState } from "react";
import { BenefitsPanel } from "@/components/BenefitsPanel";
import { ChatPanel } from "@/components/ChatPanel";
import type { CardActions } from "@/components/cards/CardList";
import { DocumentsPanel } from "@/components/DocumentsPanel";
import { Header } from "@/components/Header";
import { HelpPanel } from "@/components/HelpPanel";
import { HomePanel } from "@/components/HomePanel";
import { HospitalsPanel } from "@/components/HospitalsPanel";
import { JourneyPanel } from "@/components/JourneyPanel";
import { MobileNav } from "@/components/MobileNav";
import { Notice } from "@/components/Notice";
import { PrivacyPanel } from "@/components/PrivacyPanel";
import { Sidebar } from "@/components/Sidebar";
import { useConversations } from "@/hooks/useConversations";
import { useDocuments } from "@/hooks/useDocuments";
import { useGrievances } from "@/hooks/useGrievances";
import { useHospitalSearch } from "@/hooks/useHospitalSearch";
import { useJourney } from "@/hooks/useJourney";
import { useLanguagePreference } from "@/hooks/useLanguagePreference";
import { useMemory } from "@/hooks/useMemory";
import { useMyData } from "@/hooks/useMyData";
import { useNotice } from "@/hooks/useNotice";
import { useVoiceChat } from "@/hooks/useVoiceChat";
import { I18nContext, t } from "@/lib/i18n";
import type { Tab } from "@/lib/types";

export default function Home() {
  const { language, setLanguage } = useLanguagePreference();
  const [activeTab, setActiveTab] = useState<Tab>("home");
  const { notice, notifier } = useNotice(language);
  const chat = useVoiceChat({ language, notifier, setActiveTab });
  const conversations = useConversations(notifier);
  const documents = useDocuments(notifier);
  const memory = useMemory(notifier);
  const journey = useJourney(notifier);
  const grievances = useGrievances(notifier);
  const hospitals = useHospitalSearch(notifier);
  const myData = useMyData(notifier, () => {
    chat.reset();
    documents.close();
    memory.load();
  });

  const cardActions: CardActions = { onNavigate: setActiveTab, onSaveMemory: memory.saveSuggested };

  async function deleteConversation(id: string) {
    if ((await conversations.remove(id)) && chat.conversationId === id) chat.reset();
  }

  return (
    <I18nContext.Provider value={language}>
      <main className="min-h-screen">
        <div className="mx-auto flex min-h-screen max-w-[1440px]">
          <Sidebar activeTab={activeTab} onSelect={setActiveTab} />

          <section className="min-w-0 flex-1">
            <Header onLanguageChange={setLanguage} />

            <div className="mx-auto max-w-5xl px-4 py-7 pb-28 sm:px-8 lg:pb-10">
              <Notice message={notice} onDismiss={notifier.clear} />
              <p className="sr-only" aria-live="polite">
                {chat.announcement}
              </p>

              {activeTab === "home" && (
                <HomePanel onTalk={chat.toggleMic} onNavigate={setActiveTab} onNewChat={chat.startNewChat} />
              )}
              {activeTab === "chat" && (
                <ChatPanel
                  chat={chat}
                  conversations={conversations}
                  cardActions={cardActions}
                  onDeleteConversation={deleteConversation}
                />
              )}
              {activeTab === "hospitals" && <HospitalsPanel hospitals={hospitals} />}
              {activeTab === "documents" && (
                <DocumentsPanel documents={documents} busy={chat.busy} onExplain={chat.explainDocument} />
              )}
              {activeTab === "journey" && <JourneyPanel journey={journey} />}
              {activeTab === "help" && <HelpPanel grievances={grievances} busy={chat.busy} onAsk={chat.ask} />}
              {activeTab === "benefits" && <BenefitsPanel />}
              {activeTab === "privacy" && <PrivacyPanel memory={memory} myData={myData} />}
            </div>
            <MobileNav activeTab={activeTab} onSelect={setActiveTab} />
            <footer className="border-t border-[var(--outline)] px-6 py-4 pb-24 text-center text-[11px] text-[var(--secondary-text)] lg:pb-4">
              {t(language, "footer")}
            </footer>
          </section>
        </div>
      </main>
    </I18nContext.Provider>
  );
}
