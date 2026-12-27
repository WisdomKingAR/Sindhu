import { Component } from 'react'

// A chart that fails to load or draw must not take the answer down with it.
export default class ChartBoundary extends Component {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  render() {
    return this.state.failed ? this.props.fallback : this.props.children
  }
}
