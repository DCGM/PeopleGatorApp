# Similar faces and merging

Both tools are at the bottom of a person's **Faces** tab. A similarity score is a
suggestion, not proof of identity: check each face before you assign it.

## Assign similar faces

**Goal:** find more faces of the open person and link them.

1. Open the person's profile on **Faces** and scroll to **Found faces**. The
   badge shows the number of matches.
2. Optionally choose **Assignment: Unassigned** to hide faces that already belong
   to someone, or **Assigned elsewhere** to review only those.
3. Click a face to check it on its page, then return with the browser's Back button.
4. Select the right faces with the box in each card's corner. A bar shows how many
   are selected.
5. Click **Assign to *name***, the open person.

![Found faces filtered to Unassigned, two faces selected and Assign to Zora Cartographer](../../images/user-manual/26-found-faces.png)

**Result:** the faces join the person's faces as **Manual** and leave
**Found faces**. Faces that belonged to someone else are reassigned; the bar warns
you before you assign them.

![Found faces after the assignment with one weaker match left](../../images/user-manual/27-found-faces-assigned.png)

Each card shows the current owner or **Unassigned** and the similarity
(**sim**). **Face model** chooses which face comparison to use.

## Merge duplicate people

**Goal:** two profiles describe the same person; keep one.

1. Open the profile you want to **keep**.
2. On **Faces**, scroll to **Similar people**. Narrow the list with
   **Search people** or **Modalities** (faces, aliases, name) if needed.
3. Compare the candidates; click a card to open it.
4. Select only the duplicates with the box in each card's corner.
5. Check the bar: *Their faces and mentions will move to **name**. The selected
   records will be deleted.* Click **Merge into *name***.

![A. Novak selected under Similar people with Merge into Ada Novak](../../images/user-manual/24-merge-selection.png)

**Result:** the open profile stays. The selected profiles are deleted and their
faces and mentions move to it. Moved links become **Manual** and lose any
earlier verification, so verify them again if needed.

![Ada Novak's faces after the merge, with the moved face marked Manual](../../images/user-manual/25-merge-result.png)

The merge runs at once, without a confirmation dialog, and cannot be undone in
the application. It needs an administrator.

Administrators can also merge from the **People** list: select two or more cards,
then choose whether the **First selected** or **Last selected** person stays.

To move a single face to another person, use **Reassign** on the page instead
(see [Linking faces and mentions](LINKING_FACES_AND_MENTIONS.md)).

Next: [Verifying and correcting](VERIFYING_AND_CORRECTING.md).
