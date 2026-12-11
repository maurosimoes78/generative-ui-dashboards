import { Component, type ErrorInfo, type ReactNode } from "react";

interface Props {
  blockType: string;
  children: ReactNode;
}

/** Isolates each block: one failing renderer never blanks the whole dashboard. */
export class BlockErrorBoundary extends Component<Props, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error(`Renderer for "${this.props.blockType}" failed`, error, info.componentStack);
  }

  render() {
    if (this.state.failed) {
      return (
        <section className="card error" role="alert">
          This {this.props.blockType} block could not be displayed.
        </section>
      );
    }
    return this.props.children;
  }
}
