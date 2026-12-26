import UIKit
import Capacitor

/// The app's web view, set up to behave like a native app: the page does not rubber-band past its
/// edges (scrolling areas inside it still do), and swiping in from the left edge returns to the
/// previous page. Switching tabs is not kept in the history, so swipe back only leaves subpages.
class AppViewController: CAPBridgeViewController {
    override func capacitorDidLoad() {
        super.capacitorDidLoad()
        bridge?.registerPluginInstance(WatchBridgePlugin())
        webView?.scrollView.bounces = false
        webView?.allowsBackForwardNavigationGestures = true
    }
}
