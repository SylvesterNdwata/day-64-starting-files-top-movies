from flask import Flask, render_template, redirect, url_for, request
from flask_bootstrap import Bootstrap5
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Float
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, IntegerField, FloatField
from wtforms.validators import DataRequired, URL
import requests
import os

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

app = Flask(__name__)
SECRET_KEY = os.urandom(32)
app.config['SECRET_KEY'] = SECRET_KEY
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///movies-collection.db"
Bootstrap5(app)
db.init_app(app)

class Movie(db.Model):
    __tablename__ = "movies"
    
    id: Mapped[int] = mapped_column(Integer, nullable=False, autoincrement=True, primary_key=True)
    title: Mapped[str] = mapped_column(String(250), nullable=False, unique=True)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    rating: Mapped[float] = mapped_column(Float, nullable=True)
    review: Mapped[str] = mapped_column(String(500), nullable=True)
    img_url: Mapped[str] = mapped_column(String(250), nullable=False)

class MovieForm(FlaskForm):
    title = StringField('Movie Title', validators=[DataRequired()])
    # year = IntegerField('Year', validators=[DataRequired()])
    # description = StringField('Description', validators=[DataRequired()])
    # rating = FloatField('Rating', validators=[DataRequired()])
    # ranking = IntegerField('Ranking', validators=[DataRequired()])
    # review = StringField('Review', validators=[DataRequired()])
    # img_url = StringField('Image URL', validators=[DataRequired(), URL(message="Please enter a valid url.")])
    submit = SubmitField('Add Movie')
    
class EditMovieForm(FlaskForm):
    rating = FloatField('Your rating out of 10 e.g. 7.5',validators=[DataRequired()])
    review = StringField('Your review', validators=[DataRequired()])
    submit = SubmitField('Done')

with app.app_context():
    db.create_all()
    
    
def get_movie(title) -> list:
    tmdb_api_key = "4624cee13ef52518ecd57733a703c9a7"
    url = "https://api.themoviedb.org/3/search/movie"
    
    params = {
        "query": title,  # type: ignore
        "api_key": tmdb_api_key,
        "language": "en-US",
        "include_adult": "false"
    }
    
    headers = {
        "accept": "application/json",
        "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJhdWQiOiI0NjI0Y2VlMTNlZjUyNTE4ZWNkNTc3MzNhNzAzYzlhNyIsIm5iZiI6MTc3NjU5MDc2Ni4wNzUsInN1YiI6IjY5ZTQ5ZmFkYjZmNTIwYzc2ZTc4MGNlYyIsInNjb3BlcyI6WyJhcGlfcmVhZCJdLCJ2ZXJzaW9uIjoxfQ.gD3de0lpBvtekSj_YMYqLcunRD__k2iPmlZ1KKaGwCE"
    }


    response = requests.get(url, params=params, headers=headers)
    data = response.json()
    
    return data['results']

@app.route("/")
def home():
    movies = db.session.execute(db.select(Movie).order_by(Movie.rating.asc())).scalars().all()
    return render_template("index.html", movies=movies)

@app.route("/add", methods=['GET', 'POST'])
def add_movie():
    form = MovieForm()
    if form.validate_on_submit():
        title = form.title.data  # type: ignore
        data = get_movie(title)
        return render_template("select.html", movies=data)
    
    
    return render_template("add.html", form=form)

@app.route("/edit/<int:movie_id>", methods=['GET', 'POST'])
def edit_movie(movie_id):
    movie = db.session.execute(db.select(Movie).where(Movie.id == movie_id)).scalar()
    form = EditMovieForm()
    if form.validate_on_submit():
        movie.rating = form.rating.data    # type: ignore
        movie.review = form.review.data    # type: ignore
        db.session.commit()
        return redirect(url_for('home'))
    
    return render_template('edit.html', form=form, movie=movie)
        
    
@app.route("/delete/<int:movie_id>")
def delete_movie(movie_id: int):
    movie = db.session.execute(db.select(Movie).where(Movie.id == movie_id)).scalar()
    db.session.delete(movie)
    db.session.commit()
    return redirect(url_for('home'))
    
@app.route("/select/<int:movie_id>")
def select_movie(movie_id: int):
    url = f"https://api.themoviedb.org/3/movie/{movie_id}"
    tmdb_api_key = "4624cee13ef52518ecd57733a703c9a7"
    
    headers = {
        "accept": "application/json",
        "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJhdWQiOiI0NjI0Y2VlMTNlZjUyNTE4ZWNkNTc3MzNhNzAzYzlhNyIsIm5iZiI6MTc3NjU5MDc2Ni4wNzUsInN1YiI6IjY5ZTQ5ZmFkYjZmNTIwYzc2ZTc4MGNlYyIsInNjb3BlcyI6WyJhcGlfcmVhZCJdLCJ2ZXJzaW9uIjoxfQ.gD3de0lpBvtekSj_YMYqLcunRD__k2iPmlZ1KKaGwCE"
    }
    
    response = requests.get(url, headers=headers)
    data = response.json()
    
    new_movie = Movie(
        title=data['title'],    # type: ignore
        year=data['release_date'].split("-")[0],    # type: ignore
        description=data['overview'],   # type: ignore
        img_url=f"https://image.tmdb.org/t/p/w500{data['poster_path']}"  # type: ignore
    )
    
    db.session.add(new_movie)
    db.session.commit()
    
    return redirect(url_for('edit_movie', movie_id=new_movie.id))

if __name__ == '__main__':
    app.run(debug=True)
