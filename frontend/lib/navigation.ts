import {
  Activity,
  BookOpen,
  Clock3,
  FileText,
  Hospital,
  LifeBuoy,
  LockKeyhole,
  MessageCircle,
  type LucideIcon,
} from "lucide-react";
import type { MessageKey } from "@/lib/i18n";
import type { Tab } from "@/lib/types";

export type NavItem = { id: Tab; label: MessageKey; icon: LucideIcon };

export const NAV_ITEMS: NavItem[] = [
  { id: "home", label: "navHome", icon: Activity },
  { id: "chat", label: "navChat", icon: MessageCircle },
  { id: "hospitals", label: "navHospitals", icon: Hospital },
  { id: "help", label: "navHelp", icon: LifeBuoy },
  { id: "journey", label: "navJourney", icon: Clock3 },
  { id: "documents", label: "navDocuments", icon: FileText },
  { id: "benefits", label: "navBenefits", icon: BookOpen },
  { id: "privacy", label: "navPrivacy", icon: LockKeyhole },
];

const MOBILE_PRIMARY: Tab[] = ["home", "chat", "hospitals", "help"];

export const MOBILE_PRIMARY_ITEMS = NAV_ITEMS.filter((item) => MOBILE_PRIMARY.includes(item.id));

export const MOBILE_MORE_ITEMS = NAV_ITEMS.filter((item) => !MOBILE_PRIMARY.includes(item.id));
