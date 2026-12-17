# Notes

Working notes and plans. Not for readers; move to archive/ before the repo goes public if they
are noise.

## Parked threads

Interesting questions that don't serve this post's promise. One entry each:

### WeatherNext 3's PARDIG-trained precipitation head as a forecast for river rises

- **Seen so far:** the PARDIG docs say WeatherNext 3 has an `experimental_tp_1hr` head trained on
  PARDIG with about 15% lower CRPS than an IMERG-trained head. Not opened here.
- **Next experiment:** for E3's large-basin events, basin rain from WeatherNext 3 at 6-24 h lead
  against the observed-map lead times.
- **Why parked:** a forecast is a different promise (seeing rain that has not fallen); the post
  names it as the next step only.
- **Own post?** Yes: "Can an AI forecast see the Han River rise a day ahead?"

### PARDIG's 14-bin rain-rate probabilities

- **Seen so far:** the paper says the model outputs probabilities over 14 bins internally; the
  public store holds only the deterministic rate.
- **Why parked:** not published, nothing to measure.
