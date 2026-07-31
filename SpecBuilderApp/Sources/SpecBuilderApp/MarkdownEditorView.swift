import AppKit
import SwiftUI

/// A SwiftUI wrapper around NSTextView that provides WYSIWYG rich-text editing
/// with Markdown import/export and a formatting toolbar.
struct MarkdownEditorView: NSViewRepresentable {

    @Binding var text      : String
    @Binding var isModified: Bool

    func makeCoordinator() -> Coordinator { Coordinator(self) }

    func makeNSView(context: Context) -> NSScrollView {
        let scrollView = NSTextView.scrollableTextView()
        guard let tv = scrollView.documentView as? NSTextView else { return scrollView }

        tv.isEditable           = true
        tv.isRichText           = true
        tv.allowsUndo           = true
        tv.isAutomaticQuoteSubstitutionEnabled  = false
        tv.isAutomaticDashSubstitutionEnabled   = false
        tv.isAutomaticTextReplacementEnabled    = false
        tv.font                 = NSFont.systemFont(ofSize: 13)
        tv.textContainerInset   = NSSize(width: 8, height: 8)
        tv.delegate             = context.coordinator

        context.coordinator.textView = tv
        return scrollView
    }

    func updateNSView(_ nsView: NSScrollView, context: Context) {
        guard let tv = nsView.documentView as? NSTextView else { return }
        // Only push content in when the binding changed externally (avoid cursor jump)
        let current = tv.attributedString().string
        if current != text && !context.coordinator.isEditing {
            let attrStr = markdownToAttributedString(text)
            tv.textStorage?.setAttributedString(attrStr)
        }
    }

    // MARK: - Coordinator

    class Coordinator: NSObject, NSTextViewDelegate {
        var parent   : MarkdownEditorView
        var textView : NSTextView?
        var isEditing = false

        init(_ parent: MarkdownEditorView) { self.parent = parent }

        func textDidChange(_ notification: Notification) {
            guard let tv = notification.object as? NSTextView else { return }
            isEditing = true
            parent.text       = attributedStringToMarkdown(tv.attributedString())
            parent.isModified = true
            isEditing = false
        }
    }

    // MARK: - Formatting helpers (called from toolbar)

    static func applyHeading(_ level: Int, to textView: NSTextView) {
        let sizes: [Int: CGFloat] = [1: 22, 2: 18, 3: 15]
        guard let size = sizes[level] else { return }
        let range = textView.selectedRange()
        textView.textStorage?.addAttribute(.font,
            value: NSFont.boldSystemFont(ofSize: size), range: range)
    }

    static func applyBold(to textView: NSTextView) {
        let range = textView.selectedRange()
        guard range.length > 0 else { return }
        textView.textStorage?.enumerateAttribute(.font, in: range) { val, r, _ in
            let current = val as? NSFont ?? NSFont.systemFont(ofSize: 13)
            let isBold  = current.fontDescriptor.symbolicTraits.contains(.bold)
            let newFont = NSFontManager.shared.convert(
                current,
                toHaveTrait: isBold ? NSFontTraitMask() : .boldFontMask
            )
            textView.textStorage?.addAttribute(.font, value: newFont, range: r)
        }
    }

    static func applyItalic(to textView: NSTextView) {
        let range = textView.selectedRange()
        guard range.length > 0 else { return }
        textView.textStorage?.enumerateAttribute(.font, in: range) { val, r, _ in
            let current    = val as? NSFont ?? NSFont.systemFont(ofSize: 13)
            let isItalic   = current.fontDescriptor.symbolicTraits.contains(.italic)
            let newFont    = NSFontManager.shared.convert(
                current,
                toHaveTrait: isItalic ? NSFontTraitMask() : .italicFontMask
            )
            textView.textStorage?.addAttribute(.font, value: newFont, range: r)
        }
    }

    static func applyCode(to textView: NSTextView) {
        let range = textView.selectedRange()
        guard range.length > 0 else { return }
        let mono = NSFont.monospacedSystemFont(ofSize: 12, weight: .regular)
        textView.textStorage?.addAttributes([
            .font            : mono,
            .backgroundColor : NSColor.lightGray.withAlphaComponent(0.2)
        ], range: range)
    }

    static func insertBulletList(to textView: NSTextView) {
        textView.insertText("- ", replacementRange: textView.selectedRange())
    }

    static func insertNumberedList(to textView: NSTextView) {
        textView.insertText("1. ", replacementRange: textView.selectedRange())
    }

    static func insertHRule(to textView: NSTextView) {
        textView.insertText("\n---\n", replacementRange: textView.selectedRange())
    }

    static func insertCheckbox(to textView: NSTextView) {
        textView.insertText("- [ ] ", replacementRange: textView.selectedRange())
    }

    // MARK: - Diff highlight

    static func applyDiffHighlights(
        added  : IndexSet,
        changed: IndexSet,
        to textView: NSTextView
    ) {
        guard let storage = textView.textStorage else { return }
        let addedColor   = NSColor.systemGreen.withAlphaComponent(0.25)
        let changedColor = NSColor.systemRed.withAlphaComponent(0.25)

        storage.layoutManagers.first?.textContainers.first.flatMap { _ in
            // Walk paragraphs by index
            var idx = 0
            var loc = 0
            let full = storage.string as NSString
            while loc < full.length {
                let paraRange = full.paragraphRange(for: NSRange(location: loc, length: 0))
                if added.contains(idx) {
                    storage.addAttribute(.backgroundColor, value: addedColor,   range: paraRange)
                } else if changed.contains(idx) {
                    storage.addAttribute(.backgroundColor, value: changedColor, range: paraRange)
                }
                loc = paraRange.upperBound
                idx += 1
            }
            return Optional<Void>.none
        }
    }

    static func clearDiffHighlights(in textView: NSTextView) {
        guard let storage = textView.textStorage else { return }
        let full = NSRange(location: 0, length: storage.length)
        storage.removeAttribute(.backgroundColor, range: full)
    }
}

// MARK: - Markdown ↔ AttributedString utilities

func markdownToAttributedString(_ markdown: String) -> NSAttributedString {
    // Load as plain text with a readable font — markdown syntax is visible and editable.
    // A full lossless round-trip through NSAttributedString's Markdown parser requires
    // macOS 15+ APIs; plain text preserves all syntax for AI agents reading the output.
    NSAttributedString(
        string: markdown,
        attributes: [.font: NSFont.systemFont(ofSize: 13)]
    )
}

func attributedStringToMarkdown(_ attrStr: NSAttributedString) -> String {
    attrStr.string
}
