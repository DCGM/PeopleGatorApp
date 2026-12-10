# Linking faces and mentions

A **link** says that a face or a mention belongs to a person. You work with links
in the page editor (see [Documents and pages](documents-and-pages.md)).

## Select a face

Click a face box on the scan. A card opens next to it with the linked person, or
**Unassigned face**, and the link state. Its buttons (hover for their names):

| Button | Action |
| --- | --- |
| Magnifier — **Search people by this face** | Lists people with similar faces in the **People** panel. |
| Link — **Link to an existing profile** | Starts linking the face to a person. Shown as **Reassign to another profile** when the face is linked. |
| Person with plus — **Create and assign a new profile** | Creates a person for this face. |
| Broken link — **Unassign current profile** | Removes the link; the face stays on the page. |
| Check badge — **Verify this link** | Confirms the link (see [Verifying and correcting](verifying-and-correcting.md)). |
| Bin — **Delete detection** | Deletes the face box itself. Administrators only. |
| **×** — **Close** | Closes the card. |

![Card of an unassigned face with its action buttons](../../images/user-manual/09-face-card.png)

## Link a face to an existing person

**Goal:** say that the selected face shows a person who already has a profile.

1. Select the face.
2. Click **Link to an existing profile** (or **Reassign to another profile**).
   The cursor moves to **Name or alias** in the **People** panel.
3. Type the name and press **Enter**. Matching people appear under **Results**.
4. Check the right person and click **Assign to face** (**Reassign face** if the
   face is linked to someone else).

![People panel search for Ada Novak with Assign to face](../../images/user-manual/10-link-search.png)

**Result:** the card shows the person's name and the state **Manual**; the
button changes to **Assigned**. Click the name to open the profile.

![The face card now shows Ada Novak with state Manual](../../images/user-manual/11-face-linked.png)

Without typing a name, the **People** panel lists people on this page and in
this document first. The scope menu switches between **All people**,
**This document** and **This page**.

## Create a new person from a face

**Goal:** the face shows someone who has no profile yet.

1. Select the face and click **Create and assign a new profile**.
2. Type the **Full name** and, if you want, a **Short description (optional)**.
3. Click **Save**. **Cancel** closes the form without creating anyone.

![New profile form with a full name and short description](../../images/user-manual/13-new-profile-form.png)

**Result:** you stay on the page. The new person exists and the face is linked
to it as **Manual**. If the face was linked to someone else, it moves to the new
person.

![The face card shows the new person Marie Example as Manual](../../images/user-manual/14-new-profile-saved.png)

## Unassign or delete a face

- **Unassign current profile** removes a wrong link. The face stays on the page as
  **Unassigned** and can be linked again.
- **Delete detection** removes the face box itself, for example when it is not a
  face. Confirm with **Delete**. This cannot be undone and also removes its link.

## Work with mentions

Mentions are highlighted names in the transcription.

1. Click a highlighted name to select it. **Ctrl**/**Cmd**+click adds or removes
   another mention; **Shift**+click selects a range; **Esc** clears the selection.
2. The mention card offers the same buttons as a face card; the bin deletes the
   mention, not the transcription text.
3. To link the selected mentions, search a name in the **People** panel and click
   **Assign to mentions** on the right person.

![A selected mention with its card above the transcription](../../images/user-manual/15-mention-card.png)

To mark a name that has no mention, select its text; it may continue on the next
line. Click **Create mention**; the new mention starts **Unassigned**. If the
selection overlaps one mention, the button offers **Change mention** to correct
its extent; over several mentions it offers **Merge mentions**. Creating mentions needs the ingest permission; merging needs an
administrator.

Next: [Similar faces and merging](similar-faces-and-merging.md).
