"""
Single entry point for the whole backend.   Run from this folder:

    python run.py <command> [arguments]

Commands (in pipeline order):
    count / clean-corrupt / clean-duplicates / resize / split / augment / normalize / merge
    train-recognition / eval-recognition / predict
    gen-damage / train-unet / viz-unet / diagnose-unet
    restore-eval
    enhance-demo
    build-db / lookup
    tour
    system            full pipeline on one image
"""
import runpy
import sys

COMMANDS = {
    # preprocessing
    'count': 'preprocessing.count_images',
    'clean-corrupt': 'preprocessing.remove_corrupt',
    'clean-duplicates': 'preprocessing.remove_duplicates',
    'resize': 'preprocessing.resize_images',
    'split': 'preprocessing.split_dataset',
    'augment': 'preprocessing.augment',
    'normalize': 'preprocessing.normalize',
    'merge': 'preprocessing.merge_dataset',
    # recognition
    'train-recognition': 'recognition.train_model',
    'eval-recognition': 'recognition.show_accuracy',
    'predict': 'recognition.predict_demo',
    # damage detection
    'gen-damage': 'damage_detection.generate_synthetic_damage',
    'train-unet': 'damage_detection.train_unet_damage',
    'viz-unet': 'damage_detection.visualize_unet_results',
    'diagnose-unet': 'damage_detection.diagnose_missed_damage',
    # restoration / enhancement
    'restore-eval': 'restoration.restore_with_lama',
    'enhance-demo': 'enhancement.final_enhance',
    # retrieval + tour
    'build-db': 'retrieval.build_heritage_db',
    'lookup': 'retrieval.heritage_lookup',
    'tour': 'tour.virtual_tour',
    # whole system
    'system': 'pipeline.main_system',
}

if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(0)
    module = COMMANDS[sys.argv[1]]
    sys.argv = [module] + sys.argv[2:]   # pass remaining args to the module
    runpy.run_module(module, run_name='__main__')
