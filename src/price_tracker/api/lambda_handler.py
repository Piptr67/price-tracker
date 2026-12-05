from mangum import Mangum

from price_tracker.api.app import app

handler = Mangum(app, lifespan="off")
