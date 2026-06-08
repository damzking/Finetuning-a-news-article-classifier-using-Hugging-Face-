# Labeling Guide

## What to classify

Classify the overall sentiment of the event or situation described by the
headline and opening paragraphs. Judge the likely impact on the people or
institutions involved, not the journalist's writing style or your political
preference.

## Labels

### Positive

Use for beneficial, hopeful, successful, celebratory, or improving events.
Examples include rescues, achievements, reforms, new opportunities, and
economic or institutional progress.

### Negative

Use for harmful, tragic, threatening, deteriorating, or conflict-driven events.
Examples include deaths, violence, disease outbreaks, disasters, abuse,
serious losses, and institutional failure.

### Neutral

Use when the event has no clear positive or negative impact, is genuinely
mixed, or mainly concerns routine administration, announcements, disputes, or
political positioning without a clear outcome.

## Decision rules

1. Read the whole available text before assigning a label.
2. Consider both the headline and the opening paragraphs.
3. Choose `neutral` when positive and negative effects are balanced.
4. Label the described outcome, not merely the broad topic.
5. Mark difficult examples in `annotation_notes` for review.
6. Exclude adverts, sponsored posts, duplicate stories, and pages with missing
   content by setting `include` to `no`.

## Quality process

Label an initial shared set of 100 articles independently with two annotators.
Compare disagreements, refine this guide, and then annotate the full dataset.
Aim for a reasonably balanced number of examples per class. Keep the test set
unseen during model development.
