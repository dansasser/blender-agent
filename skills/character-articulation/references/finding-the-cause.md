# Finding the cause

The director says what they see. Find out why before you change anything. Changing timing to hide a broken part leaves it broken.

1. **Look at the frame the director means.** Then look at the same frame from the side and from below.
2. **Measure the visible parts.** Where does the leg mesh end? Where is the boot? Where is the bone?
3. **Decide which it is.** The asset itself, the export or link that brought it in, or the code that moves it.
4. **Fix it there.** Make a new version of the asset or the script. Keep the old one.
5. **Show the same frames again**, plus the frames on either side.

| What the director says | What it turned out to be | What fixed it |
|---|---|---|
| "His feet aren't attached" while he slid on his back | Each trouser leg was one solid piece, so it could not bend at the knee. Moving the foot plants earlier did nothing | Cut the leg at the knee in Blender, give thigh and shin their own pivots and hang the boot from the shin |
| "His arm turns all the way around" picking up a phone | The receiver sat the wrong way around in the cradle | Turn the receiver around on the cradle and keep the grip fixed |
| "The phone looks flat" | The case edge was level with the glass | Raise the edge and recess the glass |
| Hat goes through the car | He sat up while still under the bumper | Roll him clear first and lower the head lift |

If the part itself has to be remade, name exactly which part and get the director's yes. Modeling tools can reshape one part. They should not get the whole character.
