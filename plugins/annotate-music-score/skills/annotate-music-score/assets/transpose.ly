% One passage reset for another instrument key. Copy to the work folder, then for each printed system
% write one \score, transcribed AS PRINTED in the old key. LilyPond does the transposing.
% \transpose FROM TO: a bass clarinet part "in A" becomes "in B-flat" with \transpose f e (a half step
% down: every key moves to the next letter, e.g. F major -> E major). See references/transpose.md.
\version "2.24.0"
#(set-global-staff-size 19)   % the old staff's height in points, line 1 to line 5
\paper {
  paper-width = 720\pt  paper-height = 200\pt  indent = 0  top-margin = 20\pt  left-margin = 20\pt
  ragged-right = ##f  ragged-last = ##f
  oddHeaderMarkup = ##f  evenHeaderMarkup = ##f  oddFooterMarkup = ##f  evenFooterMarkup = ##f  tagline = ##f
}
\layout { \context { \Score
  \remove "Bar_number_engraver"
  \override MultiMeasureRest.expand-limit = 8
  \override RehearsalMark.font-size = 2
  \override RehearsalMark.self-alignment-X = #CENTER
} }

systemOne = {
  \key f \major \time 6/8
  \compressMMRests { R2.*18 \mark \markup \bold "A" R2.*10 }
  r4 r8 a'4.(\mf | c''4. f''4. | g''8) r r r4 r8 |
}

\book { \bookOutputSuffix "1"
  \paper { line-width = 539\pt }   % the old staff's width in points
  \score { \transpose f e \systemOne }
}
% A later system in the same movement prints no time signature:
% \score { \new Staff \with { \omit TimeSignature } \transpose f e \systemTwo }
