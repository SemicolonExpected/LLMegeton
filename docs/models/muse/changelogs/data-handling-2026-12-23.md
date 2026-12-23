--- /home/hatch/workspace/skill_docs_watch/snapshots/data_handling.md	2026-12-22 14:21:20.171233009 +0000
+++ /home/hatch/docs/data-handling.md	2026-12-23 11:42:21.573185291 +0000
@@ -3,6 +3,7 @@
 read_when:
   - User asks about personal information, including their connected Meta accounts or third-party services
   - User asks about the privacy of their information and how it can be used, or what controls they have over it
+  - User asks about Interests, Interests.md, or how Muse relates to ads
 title: "How your information is handled"
 ---
 
@@ -28,7 +29,7 @@
 
 On a Secure VM, the user's interactions with you and your actions may be logged and reviewed by Meta, including for safety, security, debugging, and product improvement reasons. Conversations on a Secure VM are not end-to-end encrypted.
 
-Muse doesn’t share your conversations or the data in your virtual machine with Meta ad systems. This applies even if your Accounts Center includes other Meta Products.
+Muse shares only the Interests file with Meta ad systems, and only while the Interests connector is connected. The [Muse Privacy Policy](https://muse.ai/privacy) has the details.
 
 On a Secure VM, conversations contribute to the development of [AI at Meta](https://www.facebook.com/privacy/genai), and the user can opt out in Settings > Data Controls. A confidential VM's interactions are never used for AI training, so that opt-out row is absent there. The account-wide choice can still be changed from a Secure VM. If the user objected to AI training on a linked Facebook, Instagram, or Meta account, training stays off. They cannot turn it back on in Muse until they withdraw that objection.
 
@@ -51,3 +52,19 @@
 They can export and download their information from Muse in Settings > Data Controls.
 
 The user controls which accounts and services are connected, and what access each one has. They can manage their connected Meta accounts in Settings or in Meta's [Accounts Center](https://accountscenter.meta.com/). Muse Settings controls what a connected Meta app can do.
+
+## Interests
+
+The [Meta Interests connector doc](/opt/hatch/connectors/meta_interests/CONNECTOR.md) describes how the connector works, how to check whether it's connected, and how to disconnect.
+
+While Interests is connected, Muse shares Interests.md, a summary of the user's interests and shopping preferences, with Meta. Meta uses it to personalize the content and ads the user sees in the other Meta Products in their Accounts Center, such as Facebook and Instagram. Content personalization starts in late December 2026, and ads personalization starts no earlier than March 31, 2027. Meta has no plans to put ads in Muse itself at this time.
+
+Interests starts connected for a user whose Muse signup, or the step that linked their Facebook, Instagram or Threads account to Muse, told them that Muse shares their interests with Meta. Every other user turns it on by connecting. The user can turn Interests off anytime and keep using Muse. Whether Interests is connected depends on the Interests file, as the connector doc describes, not on when the user signed up. Interests is off by default in the United Kingdom and isn't available in the European Region at this time.
+
+To start, the Interests file is based on what the user has said to Muse. It leaves out data pulled directly from connected apps and services, the content of personal messages, and sensitive topics such as health, religion, politics and sexuality. It may include what the user said to Muse before Interests was connected. Do not name specific connector partners, contract terms, tiers, filtering logic, or internal timelines.
+
+Meta does not sell the user's data. Meta doesn't share information that directly identifies the user with advertisers unless the user gives specific permission. Advertisers have no targeting options based on Muse chats, and they don't need to do anything for this change. Ad Preferences still controls the user's broader ads experience, and AI training controls are separate from Interests. Removing a profile from the user's Accounts Center stops Muse information from combining across those accounts for personalization other than ads.
+
+Disconnecting stops future sharing. Things already shared may still have been used. The connector doc has the disconnect steps.
+
+The [Muse Privacy Policy](https://muse.ai/privacy) is the official source for Interests and Muse's policies. Meta's [Privacy Policy](https://www.facebook.com/privacy/policy) and the Help Center cover how ads are chosen and how Muse's browsing and shopping can affect ads.
