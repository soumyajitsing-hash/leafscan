"""Shared model code: backbones, preprocessing and model building.

Every saved model takes raw RGB images (0-255, 224x224) and contains its own
preprocessing, so the backend never needs to know which backbone was used.

Layer names used elsewhere (Grad-CAM): "preprocess", "backbone", "gap",
"dropout", "head".
"""
import keras
from keras import layers

IMG_SIZE = 224


@keras.saving.register_keras_serializable(package="plantdoc")
class CaffePreprocess(layers.Layer):
    """ResNet50 'caffe' preprocessing: RGB -> BGR, subtract ImageNet mean."""

    def call(self, x):
        x = x[..., ::-1]
        mean = keras.ops.convert_to_tensor([103.939, 116.779, 123.68], dtype=x.dtype)
        return x - mean


@keras.saving.register_keras_serializable(package="plantdoc")
class Identity(layers.Layer):
    """No-op: MobileNetV3 and EfficientNet preprocess inside the backbone."""

    def call(self, x):
        return x


ARCHS = {
    "mobilenetv3": (lambda: keras.applications.MobileNetV3Large(
        include_top=False, weights="imagenet", input_shape=(IMG_SIZE, IMG_SIZE, 3),
        include_preprocessing=True), Identity),
    "efficientnet": (lambda: keras.applications.EfficientNetB0(
        include_top=False, weights="imagenet", input_shape=(IMG_SIZE, IMG_SIZE, 3)),
        Identity),
    "resnet50": (lambda: keras.applications.ResNet50(
        include_top=False, weights="imagenet", input_shape=(IMG_SIZE, IMG_SIZE, 3)),
        CaffePreprocess),
}


def make_backbone(arch):
    build, pre_cls = ARCHS[arch]
    backbone = build()
    backbone.name = "backbone"
    backbone.trainable = False
    return backbone, pre_cls(name="preprocess")


def make_head(n_features, n_classes):
    """Classifier head, trained on the pooled (GAP) backbone features."""
    inp = keras.Input(shape=(n_features,))
    x = layers.Dropout(0.3, name="dropout")(inp)
    out = layers.Dense(n_classes, activation="softmax", name="head")(x)
    return keras.Model(inp, out, name="classifier")


def assemble(backbone, preprocess, head):
    """Full model: raw image -> preprocess -> backbone -> gap -> dropout -> head."""
    inp = keras.Input(shape=(IMG_SIZE, IMG_SIZE, 3), name="image")
    x = preprocess(inp)
    x = backbone(x)
    x = layers.GlobalAveragePooling2D(name="gap")(x)
    for name in ("dropout", "head"):
        x = head.get_layer(name)(x)
    return keras.Model(inp, x, name="plant_disease_model")
