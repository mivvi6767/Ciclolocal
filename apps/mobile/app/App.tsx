import { useConsumer } from "../src/features/useConsumer";
import { ConsumerView } from "../src/ui/ConsumerView";

export default function App() {
  return <ConsumerView model={useConsumer()} />;
}
