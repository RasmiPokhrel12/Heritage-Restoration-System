import bhaktapurImg from '../assets/bhaktapur-durbar-square.jpg';
import boudhanathImg from '../assets/boudhanath.jpg';
import kathmanduImg from '../assets/kathmandu-durbar-square.jpg';
import pashupatinathImg from '../assets/pashupatinath.jpg';
import patanImg from '../assets/patan-durbar-square.jpg';
import swayambhunathImg from '../assets/swayambhunath.jpg';

export const HERO_PHOTO = bhaktapurImg;

/**
 * Six canonical Nepalese heritage monuments featured in the Virtual Heritage Tour section.
 * Matched dynamically to live backend sites & tours by name/title when available.
 */
export const TOUR_MONUMENTS = [
  {
    key: 'kathmandu_durbar_square',
    name: 'Kathmandu Durbar Square',
    nepali: 'काठमाडौं दरबार क्षेत्र',
    location: 'Basantapur, Kathmandu',
    photo: kathmanduImg,
    fallbackDescription:
      'Historic royal palace square of Hanuman Dhoka featuring the nine-storey Basantapur Tower, carved timber courtyards, and Malla-era temples.',
  },
  {
    key: 'patan_durbar_square',
    name: 'Patan Durbar Square',
    nepali: 'पाटन दरबार क्षेत्र',
    location: 'Lalitpur',
    photo: patanImg,
    fallbackDescription:
      'Former royal plaza of Lalitpur celebrated for the carved stone Krishna Mandir, bronze metalwork, and interconnected palace courtyards.',
  },
  {
    key: 'bhaktapur_durbar_square',
    name: 'Bhaktapur Durbar Square',
    nepali: 'भक्तपुर दरबार क्षेत्र',
    location: 'Bhaktapur',
    photo: bhaktapurImg,
    fallbackDescription:
      'Medieval brick-paved royal square housing the 55-Window Palace, the gilded Golden Gate, and surrounding pagoda temples.',
  },
  {
    key: 'swayambhunath',
    name: 'Swayambhunath',
    nepali: 'स्वयम्भूनाथ',
    location: 'Swayambhu Hill, Kathmandu',
    photo: swayambhunathImg,
    fallbackDescription:
      'Ancient hilltop stupa complex overlooking the Kathmandu Valley, crowned by a gilded spire painted with the all-seeing eyes of wisdom.',
  },
  {
    key: 'pashupatinath_temple',
    name: 'Pashupatinath Temple',
    nepali: 'पशुपतिनाथ मन्दिर',
    location: 'Bagmati River Bank, Kathmandu',
    photo: pashupatinathImg,
    fallbackDescription:
      'Sacred Hindu temple complex along the Bagmati River with a double-tiered gilded pagoda roof, silver doors, and stone riverside ghats.',
  },
  {
    key: 'boudhanath_stupa',
    name: 'Boudhanath Stupa',
    nepali: 'बौद्धनाथ स्तूप',
    location: 'Boudha, Kathmandu',
    photo: boudhanathImg,
    fallbackDescription:
      'Monumental whitewashed mandala stupa rising on three stepped terraces, serving as a vital centre of Tibetan Buddhist heritage in Nepal.',
  },
];
