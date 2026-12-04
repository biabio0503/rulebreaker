import type { ScreenProps } from "../workspace";
import GraphScreen from "./ReviewGraph";
import HistoryScreen from "./ReviewHistory";
import { PatchScreen, VerificationScreen } from "./ReviewPatch";
import "./review.css";

export default function ReviewScreens(props: ScreenProps) {
  switch (props.page) {
    case "graph":
      return <GraphScreen {...props} />;
    case "patch":
      return <PatchScreen {...props} />;
    case "verify":
      return <VerificationScreen {...props} />;
    case "history":
      return <HistoryScreen {...props} />;
    default:
      return null;
  }
}
