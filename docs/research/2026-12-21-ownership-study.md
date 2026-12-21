# Tracking rights separately from proceeds

The nine-page [Guess special committee book](https://www.sec.gov/Archives/edgar/data/912463/000119312525230454/d10665dex99c2.htm) is dated August 19, 2025. This open-reference trial uses printed pages 7 and 8. The generator received the full filing packet and original images. The text layer combines nearby labels and interleaves the two columns. We used the images for every entity, line, bullet and note. The historical adviser mark stays on the local reconstruction with explicit attribution.

## The same percentage describes different stakes

- Before the proposed deal, insiders hold 51% of Guess. Public holders have the remaining 49%.
- In the proposal, ABG acquires 51% of each of two IP entities. Insiders collectively have 49% of each. One vehicle holds legal rights and the other holds economic and beneficial rights. These are separate denominators. No voting percentage is inferred.
- Paul and Carlos own 100% of the operating parent under the proposal. The IP license runs toward operations and royalty payments return to Gold IPCo. The diagram is simplified. The adjacent text also allows other operating entities to license the IP.
- The $16.75 payment concerns shares outside the insider group. Debt repayment is a separate cash path. No value for that repayment is inferred.

## Review

The first PDF substituted a serif for the requested Avenir Next. The second used Rubik, which made small node names excessively heavy. The final export uses Rubik for headings and Liberation Sans for node text, labels and body. We compared both pages in full against the originals. The source footer is retained with a reconstruction label replacing the original confidentiality label. Both entity legends remain editable. Black ownership connectors have no invented arrowheads. Seven red and blue directed paths reproduce cash, rights, license and royalty movements.

No numeric-token differences appeared. A separate check reads the PowerPoint connectors in sequence, verifies continuity, compares start and end coordinates with source positions and expects a single terminal arrowhead per path. Mutating the origin, breaking a segment and changing a role name all failed the checks. This check is specific to these two pages. It does not prove correct interpretation of the black ownership hierarchy. Connectors are drawn in position and require manual adjustment if nodes move.

For local reproduction create packet.json in corpus/research/studio/ownership with scripts/reference_book.py targeting 7 and 8. Use scripts/reference_marks.py with the page 7 mark ID solomon, bounding box [9,627,101,650] and output marks. Keep the image-reviewed page 8 left column as steps.json, an array of 11 bullet strings in reading order. A leading > denotes a second level, and vertical bars preserve line breaks. Run scripts/ownership_guess.py with python-pptx and export Structure.pptx locally as Structure.pdf via LibreOffice. Run scripts/ownership_review.py with pypdfium2, pypdf and ReportLab for the paired review pages. Keep all evidence and outputs local.
